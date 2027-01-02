import json
from dataclasses import replace
from io import BytesIO

import pytest
from scrapy.exporters import JsonLinesItemExporter

from web_pipeline.items import PageVisit


@pytest.mark.parametrize("enabled", [True, False])
def test_page_visit_export_excludes_body(
    spider,
    homepage_response,
    enabled,
):
    spider.site_config = replace(
        spider.site_config,
        save_raw_content=enabled,
    )

    results = list(spider.parse(homepage_response))

    visit = next(
        item for item in results
        if isinstance(item, PageVisit)
    )

    feed = next(
        config
        for path, config in spider.settings["FEEDS"].items()
        if path.endswith("page_visits.jsonl")
    )

    buffer = BytesIO()

    exporter = JsonLinesItemExporter(
        buffer,
        fields_to_export=feed.get("fields"),
    )

    exporter.start_exporting()
    exporter.export_item(visit)
    exporter.finish_exporting()

    exported_visit = json.loads(buffer.getvalue())

    assert "body" not in exported_visit
    assert exported_visit["url"] == visit.url
    assert exported_visit["run_id"] == visit.run_id
    assert exported_visit["success"] is True

    assert "content_path" in exported_visit
    assert "content_size" in exported_visit
    assert "content_hash" in exported_visit