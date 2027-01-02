# System architecture

A single request serves both crawling and acquisition. The spider decides which URLs to visit. When storage is enabled, the pipeline saves supported responses before Scrapy exports the visit. Sample selection belongs to extraction, so all three strategies can use the same snapshot.

```mermaid
flowchart TD
    P["DiscoverySpider"] -->|Requests| S["Scrapy downloader"]
    S -->|Responses and failures| P
    P -->|Items| A["AcquisitionPipeline"]
    A -->|Optional write| H[(HTML and JSON)]
    A -->|Items with available metadata| F["Scrapy feed exporter"]
    F --> D[(Discovered URLs)]
    F --> V[(Page visits)]
    V -->|content_path| R[Select a shared sample]
    H --> R
    R --> X[CSS and XPath]
    R --> Y[LLM]
    R --> Z[Hybrid]
    X --> B[Compare against ground truth]
    Y --> B
    Z --> B
    classDef project fill:#1d4ed8,color:#fff
    classDef framework fill:#7e22ce,color:#fff
    classDef data fill:#166534,color:#fff
    classDef planned fill:#475569,color:#fff,stroke-dasharray:5 5
    class P,A project
    class S,F framework
    class D,V,H data
    class R,X,Y,Z,B planned
```

Blue marks project code, purple marks Scrapy, and green marks current outputs. Dashed boxes show planned stages.

## Where the response body goes

```mermaid
sequenceDiagram
    participant S as DiscoverySpider.parse()
    participant P as AcquisitionPipeline.process_item()
    participant D as Local storage
    participant F as Scrapy feed exporter
    S->>P: PageVisit with optional body
    opt Body present and media type supported
        P->>D: Write response bytes
        alt Write succeeds
            D-->>P: File saved
            P->>P: Set path, byte size and SHA-256
        else Write fails
            P->>P: Log error and keep visit outcome
        end
    end
    P->>F: Return PageVisit
    F->>D: Write JSONL without body
```

`SiteConfig.save_raw_content` defaults to `False`. Enabling it changes storage only. The same navigation rules and page budget apply. A discovery-only run cannot be reprocessed offline unless the content is available elsewhere.
