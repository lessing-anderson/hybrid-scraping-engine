# Project settings
BOT_NAME = "web_pipeline"

SPIDER_MODULES = ["web_pipeline.spiders"]
NEWSPIDER_MODULE = "web_pipeline.spiders"

# Crawler identification
USER_AGENT = "HybridScrapingEngine/0.1"

# Crawling policies
ROBOTSTXT_OBEY = True
COOKIES_ENABLED = False
TELNETCONSOLE_ENABLED = False

# Concurrency and rate limiting
CONCURRENT_REQUESTS_PER_DOMAIN = 1
DOWNLOAD_DELAY = 2
DOWNLOAD_DELAY_JITTER = 0

# Request handling
DOWNLOAD_TIMEOUT = 30

# Data export
FEED_EXPORT_ENCODING = "utf-8"
FEED_MODE = "create"

# Compatibility
DOWNLOADER_MIDDLEWARE_RESPONSE_EXCEPTIONS = True

# Resource monitoring
MEMUSAGE_ENABLED = False