import pytest

from web_pipeline.sites import SiteConfig


@pytest.mark.parametrize(
    "max_pages, depth_limit, expected_error",
    [
        (0, 1, "max_pages"),
        (-1, 1, "max_pages"),
        (5, -1, "depth_limit"),
    ],
)

def test_invalid_site_config(max_pages, depth_limit, expected_error):
    with pytest.raises(ValueError, match=expected_error):
        SiteConfig(
            name="example",
            start_urls=("https://example.com/",),
            allowed_domains=("example.com",),
            max_pages=max_pages,
            depth_limit=depth_limit,
        )

def test_start_urls_exceed_max_pages():
    with pytest.raises(ValueError, match="max_pages"):
        SiteConfig(
            name="example",
            start_urls=(
                "https://example.com/",
                "https://example.com/page/2/",
            ),
            allowed_domains=("example.com",),
            max_pages=1,
            depth_limit=1,
        )

def test_valid_site_config():
    config = SiteConfig(
        name="example",
        start_urls=("https://example.com/",),
        allowed_domains=("example.com",),
        max_pages=1,
        depth_limit=0,
    )

    assert config.max_pages == 1
    assert config.depth_limit == 0
    assert config.navigation_patterns == ()
    assert config.exclusion_patterns == ()