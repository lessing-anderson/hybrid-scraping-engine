# Discovery viewer

Each arrow points from the page that first revealed a URL to the URL it revealed. If two pages link to the same film, the inventory preserves only the first source. Expanding every branch therefore shows the recorded discovery paths, not every link on the site.

Blue marks project code, purple marks libraries, and green marks data files.

## How NetworkX builds the graph

```mermaid
flowchart TD
    D[(discovered_urls.jsonl)] --> R["read_feed()"]
    V[(page_visits.jsonl)] --> R
    R --> B["build_graph() · Match visits by URL"]
    B --> N["NetworkX DiGraph · Add nodes"]
    N --> S["Resolve each source_url"]
    S --> E["NetworkX · Add directed edges and check for cycles"]
    E --> H["render() · Embed nodes and edges as JSON"]
    H --> O[(viewer.html)]
    classDef project fill:#1d4ed8,color:#fff,stroke:#1e40af
    classDef library fill:#7e22ce,color:#fff,stroke:#581c87
    classDef data fill:#166534,color:#fff,stroke:#14532d
    class R,B,S,H project
    class N,E library
    class D,V,O data
```

1. **Nodes.** After checking that both feeds belong to the same run, `viewer/graph.py` adds one node per discovered URL. The optional visit determines its status. A missing visit leaves the node in the graph as `discovered`.
2. **Edges.** Once all nodes exist, the builder connects each known source to its child. Seeds have no parent. NetworkX checks the graph for cycles before export.
3. **Browser IDs.** Python replaces URL keys with short IDs such as `n0` and `n1` for the exported edges. The original URLs remain in the node metadata.

**Redirect example.** A request for A redirects to B, where the spider discovers C. If B has no node and only A lists B as its final URL, the viewer draws A → C. If the source cannot be resolved uniquely, C stays visible without an incoming edge and the unresolved count increases.

## How Cytoscape.js and Dagre draw the map

```mermaid
sequenceDiagram
    participant V as viewer.js
    participant C as Cytoscape.js
    participant D as Dagre
    V->>V: computeView() selects visible nodes
    V->>C: draw() loads visible nodes and edges
    C->>D: cytoscape-dagre requests a left-to-right layout
    D-->>C: Return node positions
    C-->>V: Report a node selection
    V->>C: Highlight the path to the selected node
```

| Component | Responsibility |
| --- | --- |
| `viewer.js` | Chooses what to show. Search and filters retain each match's ancestors so the path stays visible. |
| Cytoscape.js | Draws nodes and arrows, handles pan, zoom and selection, and finds predecessor edges for highlighting. |
| Dagre | Calculates positions for the visible graph through the `cytoscape-dagre` adapter. |

Expanding a branch recalculates the layout. A node can move on screen while its recorded crawl depth stays the same.

Run `uv run python -m viewer` to write `viewer.html` beside the latest pair of feeds. The HTML contains the graph data and loads the JavaScript libraries from jsDelivr. Opening it requires CDN access, but no running Python server.
