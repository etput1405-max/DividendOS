"""Official EDINET API acquisition boundary.

This adapter downloads filing metadata and document archives only. It performs
no XBRL interpretation, normalization, financial calculation, or scoring.
"""

from __future__ import annotations

import json
import io
import os
import zipfile
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable, Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode

from .base_provider import (
    ProviderBatch,
    ProviderAuthenticationError,
    ProviderConfigurationError,
    ProviderDataError,
    ProviderError,
    ProviderNotice,
    ProviderRequest,
    ProviderSnapshot,
)
from ..http_transport import windows_trust_https_transport

EDINET_API_BASE_URL = "https://api.edinet-fsa.go.jp/api/v2"
DEFAULT_TIMEOUT_SECONDS = 30.0
DEFAULT_MAXIMUM_ANNUAL_REPORTS = 25
DEFAULT_MAXIMUM_ARCHIVE_BYTES = 50_000_000
ANNUAL_SECURITIES_REPORT = "120"
AMENDED_ANNUAL_SECURITIES_REPORT = "130"
ANNUAL_CSV_NAME_TOKEN = "jpcrp030000-asr"
Transport = Callable[[str, float], bytes]


def _default_transport(url: str, timeout: float) -> bytes:
    return windows_trust_https_transport(
        url,
        {
            "Accept": "application/json, application/zip",
            "User-Agent": "DividendOS/0.3 private-data-acquisition",
        },
        timeout,
    )


class EDINETProvider:
    provider_id = "edinet"

    def __init__(
        self,
        api_key: str | None = None,
        transport: Transport | None = None,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        filing_dates: Iterable[date] | None = None,
        maximum_annual_reports: int = DEFAULT_MAXIMUM_ANNUAL_REPORTS,
        maximum_archive_bytes: int = DEFAULT_MAXIMUM_ARCHIVE_BYTES,
        existing_document_ids: Iterable[str] = (),
        priority_security_codes: Iterable[str] = (),
    ) -> None:
        self._api_key = api_key or os.environ.get("EDINET_API_KEY")
        if not self._api_key:
            raise ProviderAuthenticationError("Set EDINET_API_KEY")
        if timeout_seconds <= 0:
            raise ProviderConfigurationError("EDINET timeout must be positive")
        if maximum_annual_reports <= 0:
            raise ProviderConfigurationError(
                "EDINET maximum annual reports must be positive"
            )
        if maximum_archive_bytes <= 0:
            raise ProviderConfigurationError(
                "EDINET maximum archive bytes must be positive"
            )
        self._transport = transport or _default_transport
        self._timeout = timeout_seconds
        self._filing_dates = tuple(sorted(set(filing_dates or ())))
        self._maximum_annual_reports = maximum_annual_reports
        self._maximum_archive_bytes = maximum_archive_bytes
        self._existing_document_ids = frozenset(
            str(value) for value in existing_document_ids if str(value)
        )
        self._priority_security_codes = tuple(
            str(value) for value in priority_security_codes if str(value)
        )

    def _request(self, path: str, parameters: dict[str, Any]) -> bytes:
        query = {**parameters, "Subscription-Key": self._api_key}
        url = f"{EDINET_API_BASE_URL}/{path}?{urlencode(query)}"
        try:
            return self._transport(url, self._timeout)
        except HTTPError as exc:
            if exc.code in (401, 403):
                raise ProviderAuthenticationError(
                    "EDINET rejected API-key authentication"
                ) from None
            raise ProviderError(
                f"EDINET request failed with HTTP status {exc.code}"
            ) from None
        except (URLError, OSError, ValueError) as exc:
            raise ProviderError("EDINET request failed") from None

    @staticmethod
    def _validated_date(value: date) -> str:
        if not isinstance(value, date):
            raise ProviderConfigurationError("EDINET filing_date must be a date")
        return value.isoformat()

    def fetch_document_list(self, filing_date: date) -> list[dict[str, Any]]:
        payload_bytes = self._request(
            "documents.json",
            {"date": self._validated_date(filing_date), "type": 2},
        )
        try:
            payload = json.loads(payload_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ProviderDataError(
                "EDINET document-list response is not valid UTF-8 JSON"
            ) from exc
        records = payload.get("results") if isinstance(payload, dict) else None
        if not isinstance(records, list):
            raise ProviderDataError(
                "EDINET document-list response does not contain results"
            )
        if not all(isinstance(record, dict) for record in records):
            raise ProviderDataError(
                "EDINET document-list results contain invalid records"
            )
        return [dict(record) for record in records]

    def download_document(self, document_id: str, document_type: int = 5) -> bytes:
        if not document_id or any(character in document_id for character in "/\\?&"):
            raise ProviderConfigurationError("Invalid EDINET document ID")
        if document_type not in (1, 2, 3, 4, 5):
            raise ProviderConfigurationError(
                "EDINET document type must be between 1 and 5"
            )
        return self._request(
            f"documents/{document_id}",
            {"type": document_type},
        )

    def healthcheck(self, filing_date: date | None = None) -> dict[str, Any]:
        target_date = filing_date or datetime.now().astimezone().date()
        records = self.fetch_document_list(target_date)
        return {
            "provider": self.provider_id,
            "authenticated": True,
            "filing_date": target_date.isoformat(),
            "record_count": len(records),
        }

    @staticmethod
    def _request_dates(request: ProviderRequest) -> tuple[date, ...]:
        if request.since is None:
            return (request.as_of,)
        range_end = request.until or request.as_of
        if range_end < request.since:
            raise ProviderConfigurationError(
                "EDINET request end must not precede start"
            )
        days = (range_end - request.since).days
        if days > 31:
            raise ProviderConfigurationError(
                "EDINET filing window must not exceed 32 calendar days"
            )
        return tuple(
            request.since + timedelta(days=offset)
            for offset in range(days + 1)
        )

    @staticmethod
    def _security_code(record: dict[str, Any]) -> str:
        value = str(record.get("secCode", "")).strip()
        return value[:4] if len(value) == 5 and value.endswith("0") else value

    @staticmethod
    def _annual_candidate(record: dict[str, Any]) -> bool:
        return (
            str(record.get("docTypeCode", ""))
            in {ANNUAL_SECURITIES_REPORT, AMENDED_ANNUAL_SECURITIES_REPORT}
            and str(record.get("csvFlag", "")) == "1"
            and bool(record.get("docID"))
            and bool(record.get("secCode"))
            and str(record.get("withdrawalStatus", "0")) != "1"
        )

    def _annual_csv_text(self, document_id: str) -> str:
        archive = self.download_document(document_id, document_type=5)
        if len(archive) > self._maximum_archive_bytes:
            raise ProviderDataError(
                "EDINET annual-report archive exceeded the configured size limit"
            )
        try:
            with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
                names = [
                    name
                    for name in zipped.namelist()
                    if name.lower().endswith(".csv")
                    and ANNUAL_CSV_NAME_TOKEN in name.lower()
                ]
                if len(names) != 1:
                    raise ProviderDataError(
                        "EDINET archive did not contain one annual-report CSV"
                    )
                if (
                    zipped.getinfo(names[0]).file_size
                    > self._maximum_archive_bytes
                ):
                    raise ProviderDataError(
                        "EDINET annual-report CSV exceeded the configured size limit"
                    )
                raw = zipped.read(names[0])
        except (OSError, KeyError, zipfile.BadZipFile) as exc:
            raise ProviderDataError(
                "EDINET annual-report archive is malformed"
            ) from exc
        try:
            return raw.decode("utf-16")
        except UnicodeDecodeError as exc:
            raise ProviderDataError(
                "EDINET annual-report CSV is not valid UTF-16"
            ) from exc

    def fetch(self, request: ProviderRequest) -> ProviderSnapshot:
        filing_dates = self._filing_dates or self._request_dates(request)
        documents: list[dict[str, Any]] = []
        for filing_date in filing_dates:
            for record in self.fetch_document_list(filing_date):
                enriched = dict(record)
                enriched["_dividendos_filing_date"] = filing_date.isoformat()
                documents.append(enriched)

        priority = {
            security_code: position
            for position, security_code in enumerate(
                self._priority_security_codes
            )
        }
        historical = max(filing_dates) < request.as_of
        candidates = [
            record
            for record in documents
            if self._annual_candidate(record)
            and str(record.get("docID")) not in self._existing_document_ids
            and (
                not historical
                or not priority
                or self._security_code(record) in priority
            )
        ]
        candidates.sort(
            key=lambda record: (
                priority.get(self._security_code(record), len(priority)),
                str(record.get("submitDateTime", "")),
                str(record.get("docID", "")),
            )
        )
        notices: list[ProviderNotice] = []
        if len(candidates) > self._maximum_annual_reports:
            notices.append(
                ProviderNotice(
                    code="EDINET_ANNUAL_REPORT_LIMIT_REACHED",
                    message=(
                        f"{len(candidates)} annual reports matched; "
                        f"{self._maximum_annual_reports} were processed"
                    ),
                    dataset_id="edinet_annual_reports",
                )
            )
        annual_reports: list[dict[str, Any]] = []
        for record in candidates[: self._maximum_annual_reports]:
            document_id = str(record["docID"])
            try:
                annual_reports.append(
                    {
                        **record,
                        "annual_csv_text": self._annual_csv_text(document_id),
                    }
                )
            except ProviderDataError as exc:
                notices.append(
                    ProviderNotice(
                        code="EDINET_ANNUAL_REPORT_INVALID",
                        message=f"{document_id} was not normalized: {exc}",
                        dataset_id="edinet_annual_reports",
                    )
                )
        return ProviderSnapshot(
            provider_id=self.provider_id,
            retrieved_at=datetime.now(timezone.utc),
            batches=(
                ProviderBatch(
                    dataset_id="edinet_documents",
                    records=tuple(documents),
                ),
                ProviderBatch(
                    dataset_id="edinet_annual_reports",
                    records=tuple(annual_reports),
                ),
            ),
            notices=tuple(notices),
        )


EdinetProvider = EDINETProvider
