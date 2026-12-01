"""
Pruebas de la jerarquía de ejecución Edge -> Back -> Nube (ADR-005).
"""

import pytest

from src.shared.models import InferenceTier
from src.shared.tiering import (
    AllTiersFailedError,
    TaskComplexity,
    TierHandler,
    TierOutcome,
    TierRouter,
)


def _handler(tier, value=None, fail=False, available=True, calls=None):
    def run():
        if calls is not None:
            calls.append(tier)
        if fail:
            raise RuntimeError("boom")
        return value or tier.value

    return TierHandler(tier=tier, run=run, is_available=lambda: available)


def test_edge_is_always_tried_first_regardless_of_input_order():
    calls = []
    handlers = [
        _handler(InferenceTier.CLOUD, calls=calls),
        _handler(InferenceTier.BACK, calls=calls),
        _handler(InferenceTier.EDGE, calls=calls),
    ]
    result = TierRouter().execute(TaskComplexity.LIGHT, handlers)

    assert result.tier == InferenceTier.EDGE
    assert calls == [InferenceTier.EDGE]  # los niveles superiores ni se invocan


def test_escalates_edge_to_back_to_cloud_on_failure():
    calls = []
    handlers = [
        _handler(InferenceTier.EDGE, fail=True, calls=calls),
        _handler(InferenceTier.BACK, fail=True, calls=calls),
        _handler(InferenceTier.CLOUD, calls=calls),
    ]
    result = TierRouter().execute(TaskComplexity.LIGHT, handlers)

    assert result.tier == InferenceTier.CLOUD
    assert calls == [InferenceTier.EDGE, InferenceTier.BACK, InferenceTier.CLOUD]
    assert [a.outcome for a in result.trace] == [TierOutcome.FAILED, TierOutcome.FAILED, TierOutcome.SUCCEEDED]


def test_unavailable_tier_is_skipped_without_running():
    calls = []
    handlers = [
        _handler(InferenceTier.EDGE, available=False, calls=calls),
        _handler(InferenceTier.BACK, calls=calls),
    ]
    result = TierRouter().execute(TaskComplexity.LIGHT, handlers)

    assert result.tier == InferenceTier.BACK
    assert result.trace[0].outcome == TierOutcome.SKIPPED_UNAVAILABLE
    assert calls == [InferenceTier.BACK]


def test_heavy_task_skips_edge_by_policy():
    calls = []
    handlers = [
        _handler(InferenceTier.EDGE, calls=calls),
        _handler(InferenceTier.BACK, calls=calls),
    ]
    result = TierRouter().execute(TaskComplexity.HEAVY, handlers)

    assert result.tier == InferenceTier.BACK
    assert result.trace[0].outcome == TierOutcome.SKIPPED_INELIGIBLE
    assert InferenceTier.EDGE not in calls


def test_rejected_result_escalates():
    rejecting = TierHandler(
        tier=InferenceTier.EDGE, run=lambda: "malo", accept=lambda r: False
    )
    result = TierRouter().execute(TaskComplexity.LIGHT, [rejecting, _handler(InferenceTier.BACK)])
    assert result.tier == InferenceTier.BACK


def test_all_tiers_failing_raises_with_trace():
    with pytest.raises(AllTiersFailedError) as err:
        TierRouter().execute(
            TaskComplexity.LIGHT,
            [_handler(InferenceTier.EDGE, available=False), _handler(InferenceTier.CLOUD, fail=True)],
        )
    assert len(err.value.trace) == 2


def test_broken_availability_probe_does_not_crash_hierarchy():
    def bad_probe():
        raise OSError("sensor")

    broken = TierHandler(tier=InferenceTier.EDGE, run=lambda: "x", is_available=bad_probe)
    result = TierRouter().execute(TaskComplexity.LIGHT, [broken, _handler(InferenceTier.BACK)])
    assert result.tier == InferenceTier.BACK
