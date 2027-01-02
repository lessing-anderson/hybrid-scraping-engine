# Discovery and acquisition data contracts

Each run writes two UTF-8 JSON Lines files under `data/discovery/site=<site>/run_id=<uuid>/`. Each line contains one object. All fields are present. A trailing `?` marks a field that accepts JSON `null`.

The directory name carries the site identifier. When combining runs, read `site` from the path and `run_id` from the record. Older runs stored directly under `discovery/run_id=<uuid>/` have no site partition.

## How the feeds relate

**Discovery** adds URLs to the inventory. **Navigation** selects requests in memory. **Visits** record outcomes. The crawler exports two feeds, so there is no separate log of scheduling decisions.

```mermaid
erDiagram
    DISCOVERED_URL ||--o| PAGE_VISIT : "may have"
    PAGE_VISIT }o--o| CONTENT_FILE : references
    CONTENT_FILE {
        string content_path PK
    }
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
        boolean success
        string error_type
        string content_path FK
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

One row per outcome emitted by `parse()` or `handle_error()`. A successful page can reveal zero links. Retries do not produce individual rows.

| Field | Type | Meaning |
| --- | --- | --- |
| `final_url` | string? | Response URL after redirects. Null without an HTTP response. |
| `http_status` | integer? | Final HTTP status, including errors such as 404. Null without a response. |
| `title` | string? | First text match inside the HTML title element. Independent of `link_text`. |
| `content_type` | string? | Content-Type header including parameters, when available. |
| `fetch_method` | string | Currently `http`. |
| `fetched_at` | string | UTC timestamp when the callback recorded the outcome, in ISO 8601 format. |
| `success` | boolean | True for results from `parse()`, false for results from `handle_error()`. |
| `error_type` | string? | Exception class name on failure, null on success. |
| `content_path` | string? | Path relative to the project root, using forward slashes. |
| `content_size` | integer? | Number of bytes saved. |
| `content_hash` | string? | Hexadecimal SHA-256 digest of the saved bytes. |

## Acquisition files

`data/acquisition/site=<site>/run_id=<uuid>/<content_hash>.<extension>`

The pipeline writes the bytes from `response.body` without re-encoding HTML or reformatting JSON. The feed excludes `body` even when storage is enabled. Identical bytes with the same extension share a path within a run. Keep each visit row to preserve URL provenance.

| Media type (ignoring case and parameters) | Extension |
| --- | --- |
| `text/html`, `application/xhtml+xml` | `.html` |
| `application/json` | `.json` |

## Reading a run

```mermaid
flowchart TD
    A["Discovery row"] --> B{"Matching PageVisit?"}
    B -->|No| C["No recorded outcome"]
    B -->|Yes| D{"success"}
    D -->|true| E{"content_path present?"}
    E -->|Yes| G["Saved file reference"]
    E -->|No| H["Successful visit without a saved file reference"]
    D -->|false| F["Failure · inspect error_type and http_status"]
```

A URL excluded by navigation rules has no visit row. A 404 produces a row with `success=false` and `http_status=404`. A timeout also produces a failure row, with `http_status=null`. Keep missing outcomes distinct from recorded failures.
A write error leaves all three content fields null and preserves `success=true`. Disabled storage and unsupported media types also leave those fields null. Check the run logs for write errors. For offline extraction, select visits with a path and verify that the file exists.
