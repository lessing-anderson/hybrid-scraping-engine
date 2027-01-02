from dataclasses import fields
from datetime import UTC, datetime
from urllib.parse import urldefrag
from uuid import uuid4

import scrapy
from scrapy.linkextractors import LinkExtractor
from scrapy.spidermiddlewares.httperror import HttpError
from scrapy.http import HtmlResponse

from web_pipeline.items import DiscoveredUrl, PageVisit
from web_pipeline.sites.registry import SITES


class DiscoverySpider(scrapy.Spider):
    name = "discovery"

    custom_settings = {
        "ITEM_PIPELINES": {
            "web_pipeline.pipelines.AcquisitionPipeline": 300,
        },
        "FEEDS": {
            "data/discovery/site=%(site)s/run_id=%(run_id)s/discovered_urls.jsonl": {
                "format": "jsonlines",
                "item_classes": [DiscoveredUrl],
            },
            "data/discovery/site=%(site)s/run_id=%(run_id)s/page_visits.jsonl": {
                "format": "jsonlines",
                "item_classes": [PageVisit],
                "fields": [
                    field.name
                    for field in fields(PageVisit)
                    if field.name != "body"
                ],
            },
        },
    }

    def __init__(self, site=None, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if site not in SITES:
            available_sites = ", ".join(sorted(SITES))
            raise ValueError(
                f"Invalid or missing site: {site}. "
                f"Available sites: {available_sites}"
            )

        self.site_config = SITES[site]
        self.site = self.site_config.name

        self.run_id = str(uuid4())

        self.allowed_domains = list(self.site_config.allowed_domains)
        self.start_urls = list(self.site_config.start_urls)

        self.seen_urls = set(self.start_urls)
        self.scheduled_urls = set(self.start_urls)

        self.link_extractor = LinkExtractor(
            allow_domains=self.allowed_domains,
            unique=False,
        )

        self.navigation_extractor = LinkExtractor(
            allow_domains=self.allowed_domains,
            allow=self.site_config.navigation_patterns,
            deny=self.site_config.exclusion_patterns,
            unique=True,
        )

    @classmethod
    def from_crawler(cls, crawler, *args, **kwargs):
        spider = super().from_crawler(crawler, *args, **kwargs)

        crawler.settings.set(
            "DEPTH_LIMIT",
            spider.site_config.depth_limit,
            priority="spider",
        )

        return spider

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
                errback=self.handle_error,
                meta={"original_url": url},
            )

    def parse(self, response):
        is_html = isinstance(response, HtmlResponse)

        yield PageVisit(
            run_id=self.run_id,
            url=response.meta["original_url"],
            final_url=response.url,
            http_status=response.status,
            title=(
                response.css("title::text").get()
                if is_html
                else None
            ),
            content_type=response.headers.get(
                "Content-Type", b""
            ).decode("latin-1") or None,
            fetch_method="http",
            fetched_at=datetime.now(UTC).isoformat(),
            success=True,
            body=(
                response.body
                if self.site_config.save_raw_content
                else None
            ),
        )

        if not is_html:
            return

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

        current_depth = response.meta.get("depth", 0)
        depth_limit = self.settings.getint("DEPTH_LIMIT")

        if depth_limit and current_depth >= depth_limit:
            return

        for link in self.navigation_extractor.extract_links(response):
            if len(self.scheduled_urls) >= self.site_config.max_pages:
                break

            url, _ = urldefrag(link.url)

            if url in self.scheduled_urls:
                continue

            self.scheduled_urls.add(url)

            yield response.follow(
                url,
                callback=self.parse,
                errback=self.handle_error,
                meta={"original_url": url},
            )

    def handle_error(self, failure):
        request = failure.request

        response = (
            failure.value.response
            if failure.check(HttpError)
            else None
        )

        error_type = failure.type.__name__

        self.logger.warning(
            "Request failed | URL: %s | Error: %s",
            request.meta["original_url"],
            error_type,
        )

        yield PageVisit(
            run_id=self.run_id,
            url=request.meta["original_url"], 
            final_url=response.url if response is not None else None,
            http_status=response.status if response is not None else None,
            title=None,
            content_type=(
                response.headers.get("Content-Type", b"").decode("latin-1")
                or None
                if response is not None
                else None
            ),
            fetch_method="http",
            fetched_at=datetime.now(UTC).isoformat(),
            success=False,
            error_type=error_type,
        )