# System architecture

Web crawling builds the URL inventory. The planned acquisition stage will use that inventory to select pages and save their content. Each extraction strategy will process the same saved pages so changes to the live site cannot affect the comparison.

```mermaid
flowchart TD
    P["Project · DiscoverySpider"] -->|Select URLs| S["Scrapy · Request processing"]
    S -->|Responses and failures| P
    P -->|Items| F["Scrapy · Feed exporter"]
    F --> D[(Discovered URLs)]
    F --> V[(Visit outcomes)]
    D --> A[Select and acquire pages]
    V --> A
    A --> R[(Raw HTML and JSON)]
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
    class P project
    class S,F framework
    class D,V data
    class A,R,X,Y,Z,B planned
```

Blue marks project code, purple marks Scrapy, and green marks current outputs. Dashed boxes show planned stages.
