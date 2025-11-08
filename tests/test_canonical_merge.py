import unittest
from datetime import date, datetime, timezone

from dividendos.application.canonical_merge import merge_canonical
from dividendos.domain import CanonicalDataset, Company, SourceReference


def _company(*, provider, name, as_of, retrieved_at):
    return Company(
        company_id="JP:0000",
        security_code="0000",
        name=name,
        as_of=as_of,
        source=SourceReference(
            provider_id=provider,
            source_record_id=f"{provider}:{as_of.isoformat()}:0000",
            retrieved_at=retrieved_at,
        ),
    )


class CanonicalMergeTests(unittest.TestCase):
    def test_retrieval_time_only_is_not_a_conflict(self):
        first = _company(
            provider="jquants",
            name="Example",
            as_of=date(2025, 11, 5),
            retrieved_at=datetime(2025, 11, 5, tzinfo=timezone.utc),
        )
        second = _company(
            provider="jquants",
            name="Example",
            as_of=date(2025, 11, 5),
            retrieved_at=datetime(2025, 11, 6, tzinfo=timezone.utc),
        )

        result = merge_canonical(
            (CanonicalDataset(companies=(first,)), CanonicalDataset(companies=(second,)))
        )

        self.assertEqual(result.companies, (first,))
        self.assertEqual(result.warnings, ())

    def test_newer_same_provider_record_replaces_previous_without_conflict(self):
        current = _company(
            provider="jquants",
            name="Example Holdings",
            as_of=date(2025, 11, 5),
            retrieved_at=datetime(2025, 11, 5, tzinfo=timezone.utc),
        )
        previous = _company(
            provider="jquants",
            name="Example",
            as_of=date(2025, 11, 4),
            retrieved_at=datetime(2025, 11, 4, tzinfo=timezone.utc),
        )

        result = merge_canonical(
            (
                CanonicalDataset(companies=(current,)),
                CanonicalDataset(companies=(previous,)),
            )
        )

        self.assertEqual(result.companies, (current,))
        self.assertEqual(result.warnings, ())

    def test_different_provider_conflict_is_reported(self):
        preferred = _company(
            provider="jquants",
            name="Preferred",
            as_of=date(2025, 11, 5),
            retrieved_at=datetime(2025, 11, 5, tzinfo=timezone.utc),
        )
        conflicting = _company(
            provider="owner-csv",
            name="Conflicting",
            as_of=date(2025, 11, 5),
            retrieved_at=datetime(2025, 11, 5, tzinfo=timezone.utc),
        )

        result = merge_canonical(
            (
                CanonicalDataset(companies=(preferred,)),
                CanonicalDataset(companies=(conflicting,)),
            )
        )

        self.assertEqual(result.companies, (preferred,))
        self.assertEqual(
            [warning.code for warning in result.warnings],
            ["CANONICAL_SOURCE_CONFLICT"],
        )


if __name__ == "__main__":
    unittest.main()
