"""Generate an HTML report from a local discovery run."""

import argparse
import json
from pathlib import Path

from .graph import build_graph, latest_run

HERE = Path(__file__).resolve().parent
LIBRARIES = (
    "cytoscape@3.33.1/dist/cytoscape.min.js",
    "dagre@0.8.5/dist/dagre.min.js",
    "cytoscape-dagre@2.5.0/cytoscape-dagre.js",
)


def render(graph: dict) -> str:
    scripts = [
        f'<script src="https://cdn.jsdelivr.net/npm/{asset}" referrerpolicy="no-referrer"></script>'
        for asset in LIBRARIES
    ]
    html = (HERE / "template.html").read_text(encoding="utf-8")
    html = html.replace("/* STYLE */", (HERE / "styles.css").read_text(encoding="utf-8"))
    html = html.replace("/* APP */", (HERE / "viewer.js").read_text(encoding="utf-8"))
    html = html.replace("<!-- LIBRARIES -->", "\n".join(scripts))
    payload = json.dumps(graph, ensure_ascii=False).replace("<", "\\u003c")
    return html.replace("__DATA__", payload, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, help="Run directory (default: latest paired feeds)")
    args = parser.parse_args()
    try:
        run = args.run or latest_run(Path("data/discovery"))
        graph = build_graph(run)
        target = run / "viewer.html"
        target.write_text(render(graph), encoding="utf-8")
    except (OSError, ValueError, KeyError, ImportError) as exc:
        parser.error(str(exc))
    print(f"{len(graph['nodes'])} URLs, {len(graph['edges'])} links: {target.resolve()}")


if __name__ == "__main__":
    main()

