import pytest
from scrapy import Request
from scrapy.crawler import Crawler

from web_pipeline.items import DiscoveredUrl, PageVisit
from web_pipeline.spiders.discovery import DiscoverySpider


def test_successful_page_visit(spider, homepage_response):
    results = list(spider.parse(homepage_response))

    visits = [
        item for item in results
        if isinstance(item, PageVisit)
    ]

    assert len(visits) == 1

    visit = visits[0]

    assert visit.run_id == spider.run_id
    assert visit.url == homepage_response.url
    assert visit.final_url == homepage_response.url
    assert visit.http_status == 200
    assert visit.title == "Example Film Catalog"
    assert visit.content_type == "text/html; charset=utf-8"
    assert visit.fetch_method == "http"
    assert visit.success is True
    assert visit.error_type is None

def test_url_discovery(parse_results):
    discovered_urls = {
        item.url
        for item in parse_results
        if isinstance(item, DiscoveredUrl)
    }

    expected_urls = {
        "https://example.com/category/comedy/",
        "https://example.com/donate/",
        "https://example.com/2026/12/film-one-1960/",
        "https://example.com/2026/12/film-two-1970/",
        "https://example.com/page/2/",
    }

    assert discovered_urls == expected_urls

def test_url_deduplication(parse_results):
    urls = [
        item.url
        for item in parse_results
        if isinstance(item, DiscoveredUrl)
    ]

    assert len(urls) == len(set(urls))

@pytest.mark.parametrize(
    "url, expected_text",
    [
        (
            "https://example.com/2026/12/film-one-1960/",
            "Film One (1960)",
        ),
        (
            "https://example.com/2026/12/film-two-1970/",
            "Film Two (1970)",
        ),
        (
            "https://example.com/category/comedy/",
            "Comedy",
        ),
    ],
)
def test_link_text_selection(parse_results, url, expected_text):
    discovered_urls = {
        item.url: item.link_text
        for item in parse_results
        if isinstance(item, DiscoveredUrl)
    }

    assert discovered_urls[url] == expected_text

def test_navigation_rules(parse_results):
    requests = [
        item
        for item in parse_results
        if isinstance(item, Request)
    ]

    expected_urls = {
        "https://example.com/2026/12/film-one-1960/",
        "https://example.com/2026/12/film-two-1970/",
        "https://example.com/page/2/",
    }

    assert len(requests) == 3
    assert {request.url for request in requests} == expected_urls

def test_request_callbacks(spider, parse_results):
    requests = [
        item
        for item in parse_results
        if isinstance(item, Request)
    ]

    assert requests

    for request in requests:
        assert request.callback == spider.parse
        assert request.errback == spider.handle_error
        assert request.meta["original_url"] == request.url

def test_cross_page_deduplication(spider, page_2_response):
    results = list(spider.parse(page_2_response))

    discovered_urls = [
        item.url
        for item in results
        if isinstance(item, DiscoveredUrl)
    ]

    expected_urls = {
        "https://example.com/2026/12/film-three-1980/",
        "https://example.com/page/3/",
    }

    assert len(discovered_urls) == 2
    assert set(discovered_urls) == expected_urls

def test_discovery_metadata(spider, page_2_response):
    results = list(spider.parse(page_2_response))

    discoveries = [
        item
        for item in results
        if isinstance(item, DiscoveredUrl)
    ]

    assert discoveries

    for discovery in discoveries:
        assert discovery.run_id == spider.run_id
        assert discovery.source_url == page_2_response.url
        assert discovery.depth == 2

def test_depth_limit(spider, page_2_response):
    scheduled_before = spider.scheduled_urls.copy()

    results = list(spider.parse(page_2_response))

    requests = [
        item
        for item in results
        if isinstance(item, Request)
    ]

    assert not requests
    assert spider.scheduled_urls == scheduled_before

def test_max_pages_limit(spider, page_2_response):
    spider.settings.set("DEPTH_LIMIT", 2, priority="spider")

    results = list(spider.parse(page_2_response))

    requests = [
        item
        for item in results
        if isinstance(item, Request)
    ]

    assert len(requests) == 1
    assert len(spider.scheduled_urls) == 5
    assert requests[0].url == (
        "https://example.com/2026/12/film-three-1980/"
    )

def test_spider_state_isolation(spider, parse_results):
    another_spider = DiscoverySpider.from_crawler(
        Crawler(DiscoverySpider),
        site=spider.site,
    )

    assert spider.run_id != another_spider.run_id

    assert another_spider.seen_urls == set(
        another_spider.start_urls
    )

    assert another_spider.scheduled_urls == set(
        another_spider.start_urls
    )

    assert spider.seen_urls != another_spider.seen_urls
    assert spider.scheduled_urls != another_spider.scheduled_urls