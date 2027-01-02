from web_pipeline.sites import SiteConfig


config = SiteConfig(
    name="rarefilmm",

    # Entry points
    start_urls=(
        "https://rarefilmm.com/",
    ),
    allowed_domains=(
        "rarefilmm.com",
    ),

    # Crawling limits
    max_pages=5,
    depth_limit=1,

    # Navigation rules
    navigation_patterns=(
        r"/\d{4}/\d{2}/[^/]+/$",
        r"/page/\d+/$",
    ),
    exclusion_patterns=(),

    # Acquisition
    save_raw_content=True,
)