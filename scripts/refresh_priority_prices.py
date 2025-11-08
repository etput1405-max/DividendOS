"""Bounded J-Quants price refresh for explicitly selected companies."""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, timedelta
import json
from pathlib import Path

from dividendos.application.canonical_merge import merge_canonical
from dividendos.application.canonical_store import (
    load_canonical_store,
    update_canonical_store,
)
from dividendos.application.data_quality import with_coverage_warnings
from dividendos.application.private_read_model import build_private_read_model
from dividendos.application.ranking import regenerate_ranking
from dividendos.data.normalizers import JQuantsNormalizer
from dividendos.data.providers import JQuantsProvider, ProviderRequest
from dividendos.domain import CanonicalDataset


ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / "data" / "private"
CANONICAL = PRIVATE / "normalized" / "canonical.json"
RANKING = PRIVATE / "derived" / "ranking.json"
READ_MODEL = PRIVATE / "read-model" / "app.json"
VERSIONS = ROOT / "config" / "versions.json"
MAXIMUM_CODES_PER_RUN = 4


def _codes(values: list[str]) -> tuple[str, ...]:
    result = tuple(dict.fromkeys(value.strip() for value in values))
    if not result or len(result) > MAXIMUM_CODES_PER_RUN:
        raise ValueError(
            f"Provide between 1 and {MAXIMUM_CODES_PER_RUN} security codes"
        )
    if any(len(value) != 4 or not value.isdigit() for value in result):
        raise ValueError("Security codes must contain exactly four digits")
    return result


def _without_warnings(dataset: CanonicalDataset) -> CanonicalDataset:
    return CanonicalDataset(
        schema_version=dataset.schema_version,
        companies=dataset.companies,
        price_histories=dataset.price_histories,
        dividend_histories=dataset.dividend_histories,
        financial_statements=dataset.financial_statements,
        corporate_actions=dataset.corporate_actions,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("codes", nargs="+")
    parser.add_argument("--finalize", action="store_true")
    args = parser.parse_args()
    codes = _codes(args.codes)
    as_of = date.today()

    provider = JQuantsProvider(
        availability_lag_days=84,
        request_interval_seconds=12.1,
        max_retries=2,
        target_security_codes=codes,
        maximum_target_history_days=365,
    )
    snapshot = provider.fetch(
        ProviderRequest(
            as_of=as_of,
            since=as_of - timedelta(days=365),
            datasets=("daily_prices",),
        )
    )
    current = JQuantsNormalizer().normalize(snapshot)
    previous = load_canonical_store(CANONICAL)
    inputs = [current]
    if previous is not None:
        inputs.append(_without_warnings(previous))
    canonical = with_coverage_warnings(merge_canonical(inputs))
    store = update_canonical_store(canonical, CANONICAL)

    ranking_count = None
    read_model_count = None
    if args.finalize:
        versions = json.loads(VERSIONS.read_text(encoding="utf-8"))
        ranking = regenerate_ranking(
            canonical,
            rule_version=versions["rule_version"],
            output_path=RANKING,
            as_of=as_of,
        )
        read_model = build_private_read_model(
            canonical,
            ranking_path=RANKING,
            output_path=READ_MODEL,
        )
        ranking_count = ranking.eligible_count
        read_model_count = read_model.company_count

    records = snapshot.records_for("daily_prices")
    source_fields = sorted(records[0]) if records else []
    result = {
        "codes": list(codes),
        "price_records": len(records),
        "unadjusted_fields_present": all(
            key in source_fields for key in ("O", "H", "L", "C")
        ),
        "canonical_store": store.status,
        "ranking_count": ranking_count,
        "read_model_count": read_model_count,
        "notice_codes": dict(
            Counter(notice.code for notice in snapshot.notices)
        ),
    }
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
