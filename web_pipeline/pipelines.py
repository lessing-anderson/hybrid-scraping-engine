import hashlib
import logging
from pathlib import Path

from web_pipeline.items import PageVisit


logger = logging.getLogger(__name__)


class AcquisitionPipeline:
    CONTENT_EXTENSIONS = {
        "text/html": ".html",
        "application/xhtml+xml": ".html",
        "application/json": ".json",
    }

    def process_item(self, item):
        if not isinstance(item, PageVisit):
            return item

        if not item.success or item.body is None:
            return item

        content_type = (
            (item.content_type or "")
            .split(";")[0]
            .strip()
            .lower()
        )

        extension = self.CONTENT_EXTENSIONS.get(content_type)

        if not extension:
            return item

        content_hash = hashlib.sha256(item.body).hexdigest()

        directory = (
            Path("data")
            / "acquisition"
            / f"site={self.site}"
            / f"run_id={item.run_id}"
        )

        file_path = directory / f"{content_hash}{extension}"

        try:
            directory.mkdir(parents=True, exist_ok=True)
            file_path.write_bytes(item.body)

        except OSError:
            logger.exception(
                "Failed to save content | Run: %s",
                item.run_id,
            )
            return item

        item.content_path = file_path.as_posix()
        item.content_size = len(item.body)
        item.content_hash = content_hash

        return item

    @classmethod
    def from_crawler(cls, crawler):
        pipeline = cls()
        pipeline.site = crawler.spider.site
        return pipeline