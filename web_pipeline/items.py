from dataclasses import dataclass, field


@dataclass
class DiscoveredUrl:
    run_id: str
    url: str
    source_url: str | None
    link_text: str | None
    depth: int
    discovered_at: str


@dataclass
class PageVisit:
    run_id: str
    url: str
    final_url: str | None
    http_status: int | None
    title: str | None
    content_type: str | None
    fetch_method: str
    fetched_at: str
    success: bool
    error_type: str | None = None
    content_path: str | None = None
    content_size: int | None = None
    content_hash: str | None = None
    body: bytes | None = field(default=None, repr=False)