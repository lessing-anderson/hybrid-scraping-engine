from pathlib import Path

import pytest
from scrapy import Request
from scrapy.crawler import Crawler
from scrapy.http import HtmlResponse

from web_pipeline.spiders.discovery import DiscoverySpider
from web_pipeline.sites import SiteConfig
from web_pipeline.sites.registry import SITES

@pytest.fixture
def site_config(monkeypatch):
    config = SiteConfig(
        name="test_catalog",
        start_urls=(
            "https://example.com/",
        ),
        allowed_domains=(
            "example.com",
        ),
        max_pages=5,
        depth_limit=1,
        navigation_patterns=(
            r"/\d{4}/\d{2}/[^/]+/$",
            r"/page/\d+/$",
        ),
        exclusion_patterns=(),
    )

    monkeypatch.setitem(SITES, config.name, config)

    return config

@pytest.fixture
def spider(site_config):
    crawler = Crawler(DiscoverySpider)

    return DiscoverySpider.from_crawler(
        crawler,
        site=site_config.name,
    )


@pytest.fixture
def homepage_response(spider):
    fixture_path = Path(__file__).parent / "fixtures" / "homepage.html"

    url = spider.start_urls[0]

    request = Request(
        url=url,
        meta={
            "original_url": url,
            "depth": 0,
        },
    )

    return HtmlResponse(
        url=url,
        body=fixture_path.read_bytes(),
        encoding="utf-8",
        request=request,
        status=200,
        headers={"Content-Type": "text/html; charset=utf-8"},
    )

@pytest.fixture
def page_2_response(parse_results):
    fixture_path = Path(__file__).parent / "fixtures" / "page_2.html"

    request = next(
        item
        for item in parse_results
        if isinstance(item, Request)
        and item.url.endswith("/page/2/")
    )

    request.meta["depth"] = 1

    return HtmlResponse(
        url=request.url,
        body=fixture_path.read_bytes(),
        encoding="utf-8",
        request=request,
        status=200,
        headers={"Content-Type": "text/html; charset=utf-8"},
    )

@pytest.fixture
def parse_results(spider, homepage_response):
    return list(spider.parse(homepage_response))