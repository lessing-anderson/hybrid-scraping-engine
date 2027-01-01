from web_pipeline.sites import SiteConfig
from web_pipeline.sites.rarefilmm import config as rarefilmm


SITES: dict[str, SiteConfig] = {
    rarefilmm.name: rarefilmm,
}