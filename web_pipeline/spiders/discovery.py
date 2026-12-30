from datetime import UTC, datetime
from urllib.parse import urldefrag
from uuid import uuid4

import scrapy
from scrapy.linkextractors import LinkExtractor

from web_pipeline.items import DiscoveredUrl, PageVisit


class DiscoverySpider(scrapy.Spider):
    name = "discovery"
    allowed_domains = ["rarefilmm.com"]
    start_urls = ["https://rarefilmm.com/"]

    custom_settings = {
        "DEPTH_LIMIT": 1,
        "FEEDS": {
            "data/discovery/run_id=%(run_id)s/discovered_urls.jsonl": {
                "format": "jsonlines",
                "item_classes": [DiscoveredUrl],
            },
            "data/discovery/run_id=%(run_id)s/page_visits.jsonl": {
                "format": "jsonlines",
                "item_classes": [PageVisit],
            },
        },
    }

    link_extractor = LinkExtractor(
        allow_domains=allowed_domains,
        unique=False,
    )

    navigation_extractor = LinkExtractor(
    allow_domains=allowed_domains,
    allow=(
        r"/\d{4}/\d{2}/[^/]+/$",
        r"/page/\d+/$",
    ),
    unique=True,
)

    def __init__(self, max_pages=5, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.run_id = str(uuid4())
        self.max_pages = int(max_pages)

        if self.max_pages < 1:
            raise ValueError("max_pages must be greater than zero")

        self.seen_urls = set(self.start_urls)
        self.scheduled_urls = set(self.start_urls)

    async def start(self):
        for url in self.start_urls:
            yield DiscoveredUrl(
                run_id=self.run_id,
                url=url,
                source_url=None,
                link_text=None,
                depth=0,
                discovered_at=datetime.now(UTC).isoformat(),
            )

            yield scrapy.Request(
                url=url,
                callback=self.parse,
                meta={"original_url": url},
            )

    def parse(self, response):
        yield PageVisit(
            run_id=self.run_id,
            url=response.meta["original_url"],
            final_url=response.url,
            http_status=response.status,
            title=response.css("title::text").get(),
            content_type=response.headers.get(
                "Content-Type", b""
            ).decode("latin-1") or None,
            fetch_method="http",
            fetched_at=datetime.now(UTC).isoformat(),
        )

        links = self.link_extractor.extract_links(response)
        discovered_urls = {}

        for link in links:
            url, _ = urldefrag(link.url)
            text = link.text.strip()

            if url == response.url:
                continue

            if not discovered_urls.get(url):
                discovered_urls[url] = text

        for url, text in discovered_urls.items():
            if url not in self.seen_urls:
                self.seen_urls.add(url)

                yield DiscoveredUrl(
                    run_id=self.run_id,
                    url=url,
                    source_url=response.url,
                    link_text=text or None,
                    depth=response.meta.get("depth", 0) + 1,
                    discovered_at=datetime.now(UTC).isoformat(),
                )

        for link in self.navigation_extractor.extract_links(response):
            if len(self.scheduled_urls) >= self.max_pages:
                break

            url, _ = urldefrag(link.url)

            if url in self.scheduled_urls:
                continue

            self.scheduled_urls.add(url)

            yield response.follow(
                url,
                callback=self.parse,
                meta={"original_url": url},
            )