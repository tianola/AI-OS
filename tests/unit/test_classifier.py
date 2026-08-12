"""Classifier unit tests (tier selection is deterministic and conservative)."""

from app.orchestrator.classifier import GoalClassifier


def test_trivial_goal_tier0():
    req = GoalClassifier().classify("Say hello")
    assert req.tier == 0
    assert req.complexity == "trivial"
    assert not req.needs_verification


def test_code_goal_tier2():
    req = GoalClassifier().classify("Build a Python script to parse CSV files")
    assert req.tier >= 2
    assert req.needs_code_execution


def test_high_risk_goal_needs_approval():
    req = GoalClassifier().classify(
        "Implement payment processing", "Handle credit card payments in production"
    )
    assert req.needs_human_approval
    assert req.risk_level == "high"
    assert req.tier >= 3


def test_multi_viewpoint_tier3():
    req = GoalClassifier().classify("Compare two architectures and recommend one")
    assert req.tier >= 3
    assert req.needs_multi_viewpoint
