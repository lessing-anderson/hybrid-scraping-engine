# Discovery data contracts

Each run writes two UTF-8 JSON Lines files under `data/discovery/site=<site>/run_id=<uuid>/`. Each line contains one object. All fields are present. A trailing `?` marks a field that accepts JSON `null`.

The directory name carries the site identifier. When combining runs, read `site` from the path and `run_id` from the record. Older runs stored directly under `discovery/run_id=<uuid>/` have no site partition.

## How the feeds relate

```mermaid
erDiagram
    DISCOVERED_URL ||--o| PAGE_VISIT : "may have"
    DISCOVERED_URL {
        string run_id PK
        string url PK
        string source_url
        int depth
    }
    PAGE_VISIT {
        string run_id FK
        string url FK
        string final_url
        int http_status
    }
```

Use a **left join on `(run_id, url)`** from discoveries to visits. The diagram shows the expected relationship for the current single-visit policy. JSONL does not enforce keys.

A redirect from A to B keeps A in both `url` fields and stores B in `final_url`. Links extracted from B use B as their `source_url`, so the source may have no matching discovery row of its own.

## Shared fields

| Field | Type | Meaning |
| --- | --- | --- |
| `run_id` | string | UUID v4 shared by both feeds and the run directory. |
| `url` | string | Absolute URL without a fragment. For visits, this is the original request URL. |

## DiscoveredUrl · `discovered_urls.jsonl`

One row per distinct URL per run. The first observation determines the recorded source and depth.

| Field | Type | Meaning |
| --- | --- | --- |
| `source_url` | string? | Page where the link was found. Null for the seed. |
| `link_text` | string? | First nonempty anchor text on that page. Null for the seed or an unlabeled link. |
| `depth` | integer | Zero for the seed, otherwise the source page's depth plus one. This can exceed the configured depth limit by one level. |
| `discovered_at` | string | UTC timestamp when the spider emitted the discovery, in ISO 8601 format. |

## PageVisit · `page_visits.jsonl`

One row per response processed by the spider's `parse()` callback, including pages that reveal no new URLs.

| Field | Type | Meaning |
| --- | --- | --- |
| `final_url` | string | Response URL after redirects. |
| `http_status` | integer | HTTP status of the final response. |
| `title` | string? | First text match inside the HTML title element. Independent of `link_text`. |
| `content_type` | string? | Content-Type header including parameters, when available. |
| `fetch_method` | string | Currently `http`. |
| `fetched_at` | string | UTC timestamp when the callback processed the response, in ISO 8601 format. |

## Reading a run

```mermaid
flowchart LR
    D[54 distinct discoveries] --> J{Matching visit?}
    J -->|Yes| V[5 recorded visits]
    J -->|No| U[49 without a recorded visit]
```

This example comes from one five-page run. All five visits matched a discovery. A missing visit alone cannot distinguish a skipped URL from a failed request. Leave response fields null when deriving a consolidated inventory.
