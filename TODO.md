# Hybrid Scraping Engine — Tasks

## Crawler

- [ ] Record HTTP errors and connection failures
- [ ] Set up pytest and write local tests
- [ ] Refactor `.gitignore`

## Acquisition and extraction

- [ ] Select film detail pages
- [ ] Run `AcquisitionSpider` without repeating discovery
- [ ] Save raw HTML and JSON
- [ ] Use Playwright only when the original HTML lacks the required content
- [ ] Define the film metadata fields and extract them using CSS and XPath.

## Comparative study

- [ ] Select a sample of pages and manually verify the reference values.
- [ ] Extract the same fields using both the LLM and hybrid approaches.
- [ ] Compare precision, field coverage, processing time, and cost per page across all three approaches.

## Notes

- [ ] Make clear the definition of depht and max page in docs