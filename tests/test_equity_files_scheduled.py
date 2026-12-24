"""SV1: the capital-market and delivery files are collected every evening, with a morning retry. This pins the
schedule and the two datasets, so a silent loss of either fails here first (no workflow collected them from 24 Oct
to 4 Dec 2026)."""

from __future__ import annotations

from pathlib import Path

import yaml

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "equity-files.yml"
CRONS = [{"cron": "26 15 * * *"}, {"cron": "26 2 * * *"}]  # 20:56 and 07:56 IST


def test_equity_files_run_every_evening_with_a_morning_retry_and_by_hand():
    flow = yaml.safe_load(WORKFLOW.read_text())
    triggers = flow.get("on", flow.get(True))
    assert triggers["schedule"] == CRONS and "workflow_dispatch" in triggers


def test_both_datasets_go_through_the_librarian():
    text = WORKFLOW.read_text()
    for dataset in ("cm-bhavcopy", "security-delivery"):
        assert f"python -m fno data-librarian {dataset} --from" in text
