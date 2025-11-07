"""Provider-to-canonical private data update orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from dividendos.data.normalizers import DataNormalizer
from dividendos.data.provenance import atomic_write_json
from dividendos.data.providers import (
    DataProvider,
    ProviderError,
    ProviderRequest,
)
from dividendos.domain import (
    CANONICAL_SCHEMA_VERSION,
    CanonicalDataset,
    DataQualityWarning,
    DataState,
)
from dividendos.domain.serialization import to_primitive

from .canonical_merge import merge_canonical
from .canonical_store import (
    CanonicalStoreResult,
    load_canonical_store,
    update_canonical_store,
)
from .data_quality import with_coverage_warnings
from .evaluation_planner import EvaluationPlan, plan_evaluation
from .ranking import RankingResult, regenerate_ranking


@dataclass(frozen=True)
class ProviderBinding:
    provider: DataProvider
    normalizer: DataNormalizer


@dataclass(frozen=True)
class ProviderRun:
    provider_id: str
    status: str
    batch_count: int
    notice_count: int


@dataclass(frozen=True)
class UpdatePipelineResult:
    status: str
    providers: tuple[ProviderRun, ...]
    canonical_store: CanonicalStoreResult
    evaluation_plan: EvaluationPlan
    ranking: RankingResult
    warnings: tuple[DataQualityWarning, ...]


def run_update_pipeline(
    *,
    bindings: Iterable[ProviderBinding],
    request: ProviderRequest,
    rule_version: str,
    canonical_output: Path,
    ranking_output: Path,
    report_output: Path,
    initial_warnings: Iterable[DataQualityWarning] = (),
) -> UpdatePipelineResult:
    canonical_inputs: list[CanonicalDataset] = []
    provider_runs: list[ProviderRun] = []
    pipeline_warnings = list(initial_warnings)
    for binding in bindings:
        provider_id = binding.provider.provider_id
        try:
            snapshot = binding.provider.fetch(request)
            normalized = binding.normalizer.normalize(snapshot)
            canonical_inputs.append(normalized)
            provider_runs.append(
                ProviderRun(
                    provider_id=provider_id,
                    status="completed_with_warnings" if snapshot.notices else "completed",
                    batch_count=len(snapshot.batches),
                    notice_count=len(snapshot.notices),
                )
            )
        except (ProviderError, ValueError) as exc:
            warning = DataQualityWarning(
                code="PROVIDER_UPDATE_FAILED",
                message=f"{provider_id} update failed: {exc}",
                dataset="provider",
                state=DataState.PROVIDER_FAILURE,
                provider_id=provider_id,
            )
            pipeline_warnings.append(warning)
            provider_runs.append(
                ProviderRun(
                    provider_id=provider_id,
                    status="failed_with_warning",
                    batch_count=0,
                    notice_count=1,
                )
            )
    if pipeline_warnings:
        canonical_inputs.append(
            CanonicalDataset(
                schema_version=CANONICAL_SCHEMA_VERSION,
                warnings=tuple(pipeline_warnings),
            )
        )
    current = merge_canonical(canonical_inputs)
    previous = load_canonical_store(canonical_output)
    if previous is not None:
        previous_without_warnings = CanonicalDataset(
            schema_version=previous.schema_version,
            companies=previous.companies,
            price_histories=previous.price_histories,
            dividend_histories=previous.dividend_histories,
            financial_statements=previous.financial_statements,
            corporate_actions=previous.corporate_actions,
        )
        current = merge_canonical((current, previous_without_warnings))
    canonical = with_coverage_warnings(current)
    store_result = update_canonical_store(canonical, canonical_output)
    evaluation_plan = plan_evaluation(canonical, rule_version)
    ranking_result = regenerate_ranking(
        canonical,
        rule_version=rule_version,
        output_path=ranking_output,
        as_of=request.as_of,
    )
    status = "completed_with_warnings" if canonical.warnings else "completed"
    result = UpdatePipelineResult(
        status=status,
        providers=tuple(provider_runs),
        canonical_store=store_result,
        evaluation_plan=evaluation_plan,
        ranking=ranking_result,
        warnings=canonical.warnings,
    )
    atomic_write_json(report_output, to_primitive(result))
    return result
