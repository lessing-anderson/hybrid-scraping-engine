"""Read paired discovery feeds without importing Scrapy."""

import json
from pathlib import Path

import networkx as nx


def latest_run(root: Path) -> Path:
    candidates = [
        path.parent
        for path in root.glob("site=*/run_id=*/discovered_urls.jsonl")
        if path.is_file() and path.with_name("page_visits.jsonl").is_file()
    ]
    if not candidates:
        raise ValueError(f"No paired discovery feeds found under {root}")
    return max(candidates, key=lambda run: (run / "discovered_urls.jsonl").stat().st_mtime_ns)


def read_feed(path: Path, run_id: str) -> dict:
    rows = {}
    with path.open(encoding="utf-8-sig") as feed:
        for number, line in enumerate(feed, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if row["run_id"] != run_id or row["url"] in rows:
                raise ValueError(f"{path}:{number}: unexpected run ID or duplicate URL")
            rows[row["url"]] = row
    return rows


def visit_status(visit):
    if visit is None:
        return "discovered"
    if "success" in visit:
        return "visited" if visit["success"] else "failed"
    status = visit.get("http_status")
    return "visited" if status is not None and 200 <= status < 300 else "failed"


def build_graph(run: Path) -> dict:
    run_id = run.name.removeprefix("run_id=")
    discoveries = read_feed(run / "discovered_urls.jsonl", run_id)
    visits = read_feed(run / "page_visits.jsonl", run_id)
    if not discoveries:
        raise ValueError("The discovery feed is empty")
    if visits.keys() - discoveries.keys():
        raise ValueError("A visit has no matching discovery")

    graph = nx.DiGraph()
    aliases = {}
    for url, row in discoveries.items():
        visit = visits.get(url)
        graph.add_node(url, discovery=row, visit=visit, status=visit_status(visit))
        if visit and visit.get("final_url"):
            aliases.setdefault(visit["final_url"], []).append(url)

    # Preserve the first source. Avoid guessing when several requests share a redirect.
    unresolved = 0
    for url, row in discoveries.items():
        source = row["source_url"]
        if not source:
            continue
        if source not in graph:
            matches = aliases.get(source, [])
            if len(matches) != 1:
                unresolved += 1
                continue
            source = matches[0]
        graph.add_edge(source, url)
    if not nx.is_directed_acyclic_graph(graph):
        raise ValueError("The discovery paths contain a cycle")

    ids = {url: f"n{i}" for i, url in enumerate(graph)}
    nodes = [{"id": ids[url], **attrs} for url, attrs in graph.nodes(data=True)]
    edges = [{"source": ids[u], "target": ids[v]} for u, v in graph.edges]
    return {"run": run_id, "nodes": nodes, "edges": edges, "unresolved": unresolved}
