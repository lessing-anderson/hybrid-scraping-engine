# Discovery architecture

The spider answers two questions independently. Which URLs did we find? Which responses did we process?

**Web crawling** follows links from a seed URL. **Web scraping** retrieves content from known URLs and extracts data. The engine does not identify orphan pages. Scraping can process an orphan page if its URL is already known, but it does not discover that URL.

## Site configuration

```mermaid
flowchart LR
    R[rarefilmm.py] -->|SiteConfig| S[Site registry]
    K["site=rarefilmm"] -->|Select| S
    S -->|Seeds, domains, rules and limits| C[DiscoverySpider]
    G[settings.py] -->|Shared HTTP policies| C
```

The command selects a [registered site](../web_pipeline/sites/registry.py). Edit [rarefilmm.py](../web_pipeline/sites/rarefilmm.py) to change its crawl policy. The spider passes `depth_limit` to Scrapy as `DEPTH_LIMIT` and checks `max_pages` before selecting requests.

## 1. Web crawling lifecycle

```mermaid
flowchart LR
    A[Seed URL] --> B[DiscoveredUrl]
    A --> C[Scrapy request queue]
    C --> D[HTTP downloader]
    D --> E[Parse response]
    E --> F[PageVisit]
    E --> G[Extract links]
    G -->|New URLs| B
    G -->|Selected requests| C
    B --> H[(discovered_urls.jsonl)]
    F --> I[(page_visits.jsonl)]
```

The seed enters the inventory at depth 0 before the first request. Every response that reaches `parse()` produces a visit, even when it contributes no new links. Scrapy routes each item class to its own JSONL feed under `data/discovery/site=<site>/run_id=<uuid>/`.

Join the feeds on **`(run_id, url)`**. The spider carries the requested URL in request metadata and records the redirect destination separately as `final_url`. A missing visit can mean the URL was never selected, was filtered out, or failed before reaching the callback.

## 2. Discovery and navigation

```mermaid
flowchart TD
    A["Web Crawling · HTML response"] --> B[Inventory extractor]
    A --> K{Depth limit reached?}
    K -->|No| C[Navigation extractor]
    K -->|Yes| J
    B --> D[Keep internal links, including repeats]
    D --> E[Remove fragments and self-links]
    E --> F[Choose link text and emit new URLs]
    C --> G[Apply site inclusion and exclusion rules]
    G --> H{Visit budget available?}
    H -->|Yes| I[Schedule unseen candidates]
    H -->|No| J[Stop navigation for this page]
```

Two extractors scan the same HTML so the navigation rules can change without narrowing the inventory. A category link can appear in the inventory even when the spider only follows dated posts and pagination links.

**Discovery continues at the depth limit.** With `depth_limit=1`, a page at depth 1 can reveal URLs at depth 2. The spider records them and stops before reserving visit slots. Zero disables the depth limit.

**The budget counts selected URLs.** Each seed uses one slot. Retries, redirects and robots.txt requests can increase the HTTP request count without consuming additional slots.

## 3. Deduplication boundaries

```mermaid
flowchart LR
    A[Repeated links] --> B[discovered_urls]
    B -->|One candidate per URL per page| C[seen_urls]
    C -->|First discovery in run| D[Inventory row]
    E[Navigation candidates] --> F[scheduled_urls]
    F -->|First selection in run| G[Scrapy duplicate filter]
    G -->|New request fingerprint| H[Request queue]
```

| State | Scope | Decision |
| --- | --- | --- |
| `discovered_urls` | One response | Keep the first nonempty label so an image link cannot hide a later text link. |
| `seen_urls` | One run | Preserve the first observed source and depth. Later sources cannot update an exported row. |
| `scheduled_urls` | One run | Reserve a visit slot once per fragment-free URL, independently of inventory membership. |
| Scrapy duplicate filter | Scheduler | Check request fingerprints independently of the spider's URL sets. |

The two run-level sets grow with the number of distinct URLs. This keeps the implementation simple for bounded crawls. The inventory preserves first discovery, so it cannot reconstruct every link between pages.
