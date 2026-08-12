"""Task graph builder unit tests."""

from app.models.schemas import DeployRequest
from app.orchestrator.task_graph import TaskGraphBuilder


def _req(tier: int, **kw) -> DeployRequest:
    defaults = dict(
        complexity="medium",
        needs_verification=True,
        needs_code_execution=True,
        needs_multi_viewpoint=False,
        risk_level="low",
        needs_human_approval=False,
    )
    defaults.update(kw)
    return DeployRequest(tier=tier, **defaults)


def test_tier0_single_agent():
    out = TaskGraphBuilder().build("g1", "Say hi", _req(0, needs_code_execution=False, needs_verification=False, complexity="trivial"))
    roles = [t.role for t in out["tasks"]]
    assert "analyst" in roles or "writer" in roles
    assert len(out["tasks"]) <= 2


def test_tier2_includes_coder_and_tester():
    out = TaskGraphBuilder().build("g1", "Build a CLI", _req(2))
    roles = {t.role for t in out["tasks"]}
    assert "coder" in roles
    assert "tester" in roles


def test_tier3_full_chain_with_dependencies():
    out = TaskGraphBuilder().build("g1", "Production service", _req(3))
    roles = {t.role for t in out["tasks"]}
    assert {"coder", "tester", "reviewer"} <= roles
    by_role = {t.role: t for t in out["tasks"]}
    assert by_role["tester"].id in by_role["reviewer"].depends_on
    assert by_role["coder"].id in by_role["tester"].depends_on
