# Testing the engine

The suite runs offline. It passes local HTML and simulated failures directly to the spider, so changes to the live catalog do not affect the results.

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

## What the 25 cases cover

| Module | Cases | Behavior |
| --- | ---: | --- |
| Site configuration | 5 | Reject invalid limits and excess seed URLs. Accept boundary values and empty rule sets. |
| Discovery | 13 | Check visit metadata, link selection, deduplication, callbacks, crawl limits and state isolation. |
| Failure handling | 7 | Check empty HTML, HTTP 403/404/500, timeout, DNS failure and connection refusal. |

## How two pages share crawl state

```mermaid
flowchart TD
    C["site_config · test_catalog"] --> S[spider]
    S --> H[homepage_response]
    A[homepage.html] --> H
    H --> P["parse_results · first parse"]
    S --> P
    P -->|Request for /page/2/| R[page_2_response]
    B[page_2.html] --> R
    R --> T[Second parse]
    S -->|Same instance| T
```

Shared fixtures use `monkeypatch` to register a temporary catalog with its own domain, rules and limits. Each test gets a fresh spider. Within a test, pytest reuses that instance so the second page sees the URLs already discovered and scheduled on the first.
