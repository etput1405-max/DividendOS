"""Inspect one public EDINET annual-report CSV archive without saving it."""

from __future__ import annotations

import csv
import io
import json
import zipfile
from datetime import date

from dividendos.data.providers import EDINETProvider

PROBE_DATE = date(2025, 6, 27)
ANNUAL_SECURITIES_REPORT = "120"


def main() -> int:
    provider = EDINETProvider()
    documents = provider.fetch_document_list(PROBE_DATE)
    candidates = [
        item
        for item in documents
        if str(item.get("docTypeCode", "")) == ANNUAL_SECURITIES_REPORT
        and str(item.get("csvFlag", "")) == "1"
        and item.get("secCode")
    ]
    result: dict[str, object] = {
        "filing_date": PROBE_DATE.isoformat(),
        "annual_csv_count": len(candidates),
    }
    if not candidates:
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    selected = candidates[0]
    archive = provider.download_document(str(selected["docID"]), document_type=5)
    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
        csv_names = [
            name for name in zipped.namelist() if name.lower().endswith(".csv")
        ]
        result["document"] = {
            "doc_id": selected.get("docID"),
            "security_code": selected.get("secCode"),
            "filer_name": selected.get("filerName"),
            "period_start": selected.get("periodStart"),
            "period_end": selected.get("periodEnd"),
            "submit_datetime": selected.get("submitDateTime"),
        }
        result["csv_names"] = csv_names
        previews = []
        for name in csv_names[:3]:
            raw = zipped.read(name)
            text = raw.decode("utf-16", errors="strict")
            rows = list(csv.reader(io.StringIO(text), delimiter="\t"))
            previews.append(
                {
                    "name": name,
                    "header": rows[0] if rows else [],
                    "first_rows": [
                        row[:9]
                        for row in rows[1:21]
                    ],
                }
            )
        result["previews"] = previews
    result["security"] = {
        "credential_value_emitted": False,
        "archive_saved": False,
    }
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
