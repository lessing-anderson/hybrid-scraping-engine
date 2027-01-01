import pytest
from scrapy.exceptions import (
    CannotResolveHostError,
    DownloadConnectionRefusedError,
    DownloadTimeoutError,
)
from scrapy.spidermiddlewares.httperror import HttpError
from twisted.python.failure import Failure

from web_pipeline.items import PageVisit

def test_empty_page(spider, homepage_response):
    response = homepage_response.replace(body=b"")

    visit, = spider.parse(response)

    assert isinstance(visit, PageVisit)
    assert visit.success is True
    assert visit.http_status == 200
    assert visit.title is None
    assert visit.error_type is None

@pytest.mark.parametrize("status", [403, 404, 500])
def test_http_error(spider, homepage_response, status):
    response = homepage_response.replace(status=status)

    failure = Failure(HttpError(response))
    failure.request = response.request

    visit, = spider.handle_error(failure)

    assert isinstance(visit, PageVisit)
    assert visit.success is False
    assert visit.error_type == "HttpError"
    assert visit.http_status == status
    assert visit.url == failure.request.meta["original_url"]
    assert visit.final_url == response.url
    assert visit.content_type == "text/html; charset=utf-8"

@pytest.mark.parametrize(
    "error_class",
    [
        DownloadTimeoutError,
        CannotResolveHostError,
        DownloadConnectionRefusedError,
    ],
)
def test_network_failure(spider, homepage_response, error_class):
    failure = Failure(error_class())
    failure.request = homepage_response.request

    visit, = spider.handle_error(failure)

    assert isinstance(visit, PageVisit)
    assert visit.success is False
    assert visit.error_type == error_class.__name__
    assert visit.url == failure.request.meta["original_url"]
    assert visit.http_status is None
    assert visit.final_url is None
    assert visit.content_type is None