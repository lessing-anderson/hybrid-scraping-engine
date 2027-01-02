# Hybrid Scraping Engine — Tasks

## Acquisition

- [x] Add a per-site `save_raw_content` option to `SiteConfig`.
- [x] Record the relative file path, byte size and SHA-256 hash in `PageVisit`.
- [x] Save successful HTML and JSON responses during crawling under `data/acquisition/site=<site>/run_id=<run_id>/` without requesting pages again.
- [x] Test enabled and disabled storage, failed visits, write errors and file integrity.
- [x] Document the storage layout and the updated visit contract.
- [x] Verify that the JSONL export excludes the response body in both storage modes.
- [ ] Use Playwright only when the original HTML lacks required content.

## Extraction

- [ ] Select film detail pages from `page_visits.jsonl` with saved content.
- [ ] Define film metadata fields and extract them using CSS and XPath.
- [ ] Verify that extraction can run again offline on the same files.

## Comparative study

- [ ] Select a sample of pages and manually verify the reference values.
- [ ] Extract the same fields using both the LLM and hybrid approaches.
- [ ] Compare precision, field coverage, processing time, and cost per page across all three approaches.

## Notes

- [ ] 