# Web crawling

## DiscoverySpider and Scrapy

Blue boxes are project methods. Purple boxes are Scrapy components. Green cylinders are the files Scrapy writes.

```mermaid
flowchart TD
    A["DiscoverySpider.start()"] -->|Seed request| Q["Scrapy scheduler"]
    Q --> D["Downloader and middleware"]
    D -->|Accepted response| B["parse(response)"]
    D -->|Final failure| C["handle_error(failure)"]
    B -->|Follow-up requests| Q
    A -->|DiscoveredUrl| P["AcquisitionPipeline.process_item()"]
    B -->|DiscoveredUrl and PageVisit| P
    C -->|PageVisit| P
    P -->|Items| F["Feed exporter"]
    F --> U[(discovered_urls.jsonl)]
    F --> V[(page_visits.jsonl)]
    classDef custom fill:#1d4ed8,color:#fff,stroke:#1e40af
    classDef native fill:#7e22ce,color:#fff,stroke:#581c87
    classDef data fill:#166534,color:#fff,stroke:#14532d
    class A,B,C,P custom
    class Q,D,F native
    class U,V data
```

Scrapy calls `start()` to begin the run. Each request names two callbacks. Scrapy calls `parse()` for an accepted response or `handle_error()` for a final failure. The spider yields requests for scheduling and items for export.

## Discovery, navigation and visits

1. **Discovery** records each URL once in `discovered_urls.jsonl`, keeping its first source and depth.
2. **Navigation** selects seeds automatically. For other URLs, the spider checks the site's link patterns, depth and remaining page slots.
3. **Visit** records the outcome in `page_visits.jsonl`. Only successful pages can reveal more links.

```mermaid
flowchart TD
    A[URL discovered] --> B{Selected for navigation?}
    B -->|No| C[Inventory only]
    B -->|Yes| D[Request]
    D --> E{Outcome}
    E -->|Success| F["parse()<br/>PageVisit · success=true"]
    E -->|Final failure| G["handle_error()<br/>PageVisit · success=false"]
    F --> J{HtmlResponse?}
    J -->|Yes| H[Extract links for discovery]
    J -->|No| I
    G --> I[Stop this branch]

    classDef success fill:#166534,color:#fff,stroke:#14532d
    classDef failure fill:#991b1b,color:#fff,stroke:#7f1d1d
    class F success
    class G failure
```

## Visit eligibility and crawl limits

**When does a URL use a slot?** Each seed reserves one at startup. For a new link that matches the site rules, the spider checks both limits before adding the URL to `scheduled_urls`.

| Setting | Rule |
| --- | --- |
| `depth_limit` | The seed is at depth 0. A link is within range when its parent's depth plus one is at most the limit. Setting 0 disables this check. |
| `max_pages` | A slot is available while `len(scheduled_urls) < max_pages`. All seeds and depths share one budget. It never resets at a new depth. |

**When does a URL count as a visit?** A visit is recorded when a callback emits a `PageVisit`. A 404 or timeout counts as a failed visit and keeps its slot. Retries use the same slot. A request filtered out before either callback runs can consume a slot without producing a visit row.

```mermaid
flowchart LR
    S["Seed · depth 0"] --> A["A · depth 1"]
    S --> B["B · depth 1"]
    A --> C["C · depth 2"]
```

Assume all links qualify and all requests succeed. The spider discovers C while parsing A, before it checks whether to follow C.

| depth_limit | max_pages | Visited | What happens to C? |
| ---: | ---: | --- | --- |
| 1 | 5 | Seed, A, B | Too deep, even with two slots left. |
| 2 | 3 | Seed, A, B | Within depth, but all slots are taken. |
| 2 | 4 | Seed, A, B, C | Both limits allow the visit. |
