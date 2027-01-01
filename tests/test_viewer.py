import json
from pathlib import Path

import pytest

from viewer.graph import build_graph, latest_run


@pytest.fixture
def run(tmp_path):
    folder = tmp_path / "site=test" / "run_id=abc"
    folder.mkdir(parents=True)
    return folder


def write_rows(run: Path, name: str, rows):
    text = "".join(json.dumps({"run_id": "abc", **row}) + "\n" for row in rows)
    (run / name).write_text(text, encoding="utf-8")


def test_join_and_redirect(run):
    write_rows(run, "discovered_urls.jsonl", [
        {"url": "a", "source_url": None},
        {"url": "b", "source_url": "redirect"},
        {"url": "c", "source_url": "redirect"},
    ])
    write_rows(run, "page_visits.jsonl", [
        {"url": "a", "final_url": "redirect", "http_status": 200},
        {"url": "b", "success": False, "http_status": None},
    ])
    report = build_graph(run)
    assert [node["status"] for node in report["nodes"]] == ["visited", "failed", "discovered"]
    assert report["edges"] == [{"source": "n0", "target": "n1"}, {"source": "n0", "target": "n2"}]
    assert latest_run(run.parent.parent) == run


def test_unresolved_source_is_preserved(run):
    write_rows(run, "discovered_urls.jsonl", [{"url": "a", "source_url": "unknown"}])
    write_rows(run, "page_visits.jsonl", [])
    report = build_graph(run)
    assert report["unresolved"] == 1
    assert report["edges"] == []


@pytest.mark.parametrize("rows", [
    [{"url": "a", "source_url": "a"}],
    [{"url": "a", "source_url": None, "run_id": "wrong"}],
    [{"url": "a", "source_url": None}] * 2,
])
def test_invalid_graph(run, rows):
    write_rows(run, "discovered_urls.jsonl", rows)
    write_rows(run, "page_visits.jsonl", [])
    with pytest.raises(ValueError):
        build_graph(run)
