"""Provider-independent canonical coverage and quality checks."""

from __future__ import annotations

from dataclasses import replace

from dividendos.domain import CanonicalDataset, DataQualityWarning, DataState


def with_coverage_warnings(dataset: CanonicalDataset) -> CanonicalDataset:
    warnings = list(dataset.warnings)
    checks = (
        (
            dataset.companies,
            "COMPANY_DATA_MISSING",
            "companies",
            "No canonical company records are available",
        ),
        (
            dataset.price_histories,
            "PRICE_DATA_MISSING",
            "price_histories",
            "No price history is available; Buying Opportunity is skipped",
        ),
        (
            dataset.dividend_histories,
            "DIVIDEND_DATA_MISSING",
            "dividend_histories",
            "No dividend history is available",
        ),
        (
            dataset.financial_statements,
            "FINANCIAL_DATA_MISSING",
            "financial_statements",
            "No financial statements are available; Company Quality is skipped",
        ),
        (
            dataset.corporate_actions,
            "CORPORATE_ACTION_DATA_MISSING",
            "corporate_actions",
            "No corporate-action history is available; adjusted history is unsupported",
        ),
    )
    existing_codes = {warning.code for warning in warnings}
    for values, code, target, message in checks:
        if not values and code not in existing_codes:
            warnings.append(
                DataQualityWarning(
                    code=code,
                    message=message,
                    dataset=target,
                    state=DataState.MISSING,
                )
            )
    return replace(dataset, warnings=tuple(warnings))
