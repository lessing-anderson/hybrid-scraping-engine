from dataclasses import dataclass


@dataclass(frozen=True)
class SiteConfig:
    name: str
    start_urls: tuple[str, ...]
    allowed_domains: tuple[str, ...]
    max_pages: int
    depth_limit: int
    navigation_patterns: tuple[str, ...] = ()
    exclusion_patterns: tuple[str, ...] = ()
    save_raw_content: bool = False


    def __post_init__(self):
        if self.max_pages < 1:
            raise ValueError("max_pages must be greater than zero")

        if self.depth_limit < 0:
            raise ValueError("depth_limit must be non-negative")

        if len(self.start_urls) > self.max_pages:
            raise ValueError(
                "max_pages must be at least the number of start URLs"
            )