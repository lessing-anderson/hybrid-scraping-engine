import hashlib
from pathlib import Path
from types import SimpleNamespace

import pytest

from web_pipeline.items import DiscoveredUrl, PageVisit
from web_pipeline.pipelines import AcquisitionPipeline


@pytest.fixture
def pipeline(tmp_path, monkeypatch, spider):
    monkeypatch.chdir(tmp_path)

    crawler = SimpleNamespace(spider=spider)

    return AcquisitionPipeline.from_crawler(crawler)


@pytest.fixture
def page_visit():
    return PageVisit(
        run_id="test-run",
        url="https://example.com/film/",
        final_url="https://example.com/film/",
        http_status=200,
        title="Example Film",
        content_type="text/html; charset=utf-8",
        fetch_method="http",
        fetched_at="2026-01-01T00:00:00+00:00",
        success=True,
        body=b"<html><title>Example Film</title></html>",
    )

@pytest.mark.parametrize(
    ("content_type", "body", "extension"),
    [
        (
            "text/html; charset=utf-8",
            b"<html><body>Example</body></html>",
            ".html",
        ),
        (
            "application/json",
            b'{"title": "Example Film"}',
            ".json",
        ),
        (
            "application/json; charset=utf-8",
            b'{"id": 123}',
            ".json",
        ),
        (
            "application/xhtml+xml",
            b"<html></html>",
            ".html",
        ),
    ],
)
def test_save_supported_content(
    pipeline,
    page_visit,
    content_type,
    body,
    extension,
):
    page_visit.content_type = content_type
    page_visit.body = body

    result = pipeline.process_item(page_visit)

    expected_hash = hashlib.sha256(body).hexdigest()

    expected_path = (
        Path("data")
        / "acquisition"
        / "site=test_catalog"
        / "run_id=test-run"
        / f"{expected_hash}{extension}"
    )

    assert result is page_visit
    assert expected_path.is_file()
    assert expected_path.read_bytes() == body
    assert result.content_path == expected_path.as_posix()
    assert result.content_size == len(body)
    assert result.content_hash == expected_hash

@pytest.mark.parametrize(
    "content_type",
    [
        "application/pdf",
        "image/jpeg",
        "text/plain",
        None,
    ],
)
def test_ignore_unsupported_content(
    pipeline,
    page_visit,
    content_type,
):
    page_visit.content_type = content_type

    result = pipeline.process_item(page_visit)

    assert result is page_visit
    assert result.content_path is None
    assert result.content_size is None
    assert result.content_hash is None
    assert not Path("data").exists()

def test_skip_visit_without_body(pipeline, page_visit):
    page_visit.body = None

    result = pipeline.process_item(page_visit)

    assert result is page_visit
    assert result.content_path is None
    assert result.content_size is None
    assert result.content_hash is None
    assert not Path("data").exists()

def test_skip_failed_visit(pipeline, page_visit):
    page_visit.success = False
    page_visit.http_status = 404
    page_visit.error_type = "HttpError"

    result = pipeline.process_item(page_visit)

    assert result is page_visit
    assert result.content_path is None
    assert result.content_size is None
    assert result.content_hash is None
    assert not Path("data").exists()

def test_ignore_discovered_url(pipeline):
    item = DiscoveredUrl(
        run_id="test-run",
        url="https://example.com/film/",
        source_url="https://example.com/",
        link_text="Example Film",
        depth=1,
        discovered_at="2026-01-01T00:00:00+00:00",
    )

    result = pipeline.process_item(item)

    assert result is item
    assert not Path("data").exists()

def test_identical_content_shares_same_file(
    pipeline,
    page_visit,
):
    first_result = pipeline.process_item(page_visit)

    first_path = first_result.content_path
    first_hash = first_result.content_hash

    page_visit.url = "https://example.com/another-film/"
    page_visit.final_url = page_visit.url

    second_result = pipeline.process_item(page_visit)

    files = list(Path("data").rglob("*.html"))

    assert second_result.content_path == first_path
    assert second_result.content_hash == first_hash
    assert len(files) == 1

def test_storage_error_preserves_visit(
    pipeline,
    page_visit,
    monkeypatch,
    caplog,
):
    def raise_storage_error(self, data):
        raise OSError("Disk write failed")

    monkeypatch.setattr(
        Path,
        "write_bytes",
        raise_storage_error,
    )

    result = pipeline.process_item(page_visit)

    assert result is page_visit
    assert result.success is True
    assert result.content_path is None
    assert result.content_size is None
    assert result.content_hash is None
    assert "Failed to save content" in caplog.text