# Testing the engine

The suite runs offline. It passes local HTML, JSON and simulated failures directly to the spider, so changes to the live catalog do not affect the results.

## Run the tests

From the project root, install the locked dependencies, including pytest, then run the suite.

```bash
uv sync --locked
uv run python -m pytest -v
```

To investigate a regression, run one module or a single test by name.

```bash
uv run python -m pytest tests/test_discovery_errors.py -v
uv run python -m pytest tests/test_discovery.py::test_depth_limit -v
```

## What the 48 cases cover

| Module | Cases | Behavior |
| --- | ---: | --- |
| Site configuration | 5 | Reject invalid limits and excess seed URLs. Accept boundary values and empty rule sets. |
| Discovery | 16 | Check JSON handling, both storage settings, visit metadata, link selection, deduplication, callbacks, crawl limits and state isolation. |
| Failure handling | 7 | Check empty HTML, HTTP 403/404/500, timeout, DNS failure and connection refusal. |
| Acquisition pipeline | 13 | Check formats, exact bytes, paths, hashes, shared files, skipped items and write failures. |
| Feed export | 2 | Exclude `body` and retain storage fields with acquisition enabled and disabled. |
| Discovery viewer | 5 | Check graph construction, redirects, unresolved sources and invalid inputs. |

## Storage and export boundaries

```mermaid
flowchart LR
    A[PageVisit] --> B[AcquisitionPipeline]
    B --> C["Temporary files · tmp_path"]
    A --> D["JsonLinesItemExporter"]
    E["Spider FEEDS fields"] --> D
    D --> F["BytesIO · parse JSON"]
```

Pipeline tests write real files in a temporary working directory. Export tests serialize visits in memory with Scrapy's JSON Lines exporter. They check the output fields independently of the pipeline and do not run a full crawl.

## How two pages share crawl state

```mermaid
flowchart TD
    M["pytest · monkeypatch"] --> C["site_config · test_catalog"]
    C --> S[spider]
    X["Scrapy · HtmlResponse"] --> H
    X --> R
    S --> H[homepage_response]
    A[homepage.html] --> H
    H --> P["parse_results · first parse"]
    S --> P
    P -->|Request for /page/2/| R[page_2_response]
    B[page_2.html] --> R
    R --> T[Second parse]
    S -->|Same instance| T
    classDef project fill:#1d4ed8,color:#fff,stroke:#1e40af
    classDef framework fill:#7e22ce,color:#fff,stroke:#581c87
    class C,S,H,P,R,T project
    class M,X framework
```

Blue nodes are project fixtures and test steps. Purple nodes are pytest and Scrapy utilities.

Shared fixtures use `monkeypatch` to register a temporary catalog with its own domain, rules and limits. Each test gets a fresh spider. Within a test, pytest reuses that instance so the second page sees the URLs already discovered and scheduled on the first.
