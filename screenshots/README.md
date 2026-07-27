# Screenshots & Output Previews

This directory contains visual previews of the CLI execution and sample output:

## Terminal Execution Preview
```text
$ python scraper.py "external harddrive"
2026-07-27 15:28:18,163 [INFO] Starting scraping pipeline for search term: 'external harddrive'
2026-07-27 15:28:18,163 [INFO] Fetching search results from URL: https://mdcomputers.in/?route=product/search&search=external+harddrive
2026-07-27 15:28:18,381 [INFO] Successfully fetched page content (45210 bytes).
2026-07-27 15:28:18,420 [INFO] Found 12 product items. Extracting fields...
2026-07-27 15:28:18,450 [INFO] Successfully extracted 12 products.
2026-07-27 15:28:18,460 [INFO] Successfully exported 12 products to CSV: output/results.csv
2026-07-27 15:28:18,461 [INFO] Pipeline complete. Extracted 12 items.
```

## CSV Spreadsheet Layout Preview
```text
Product Name | Current Price | Original Price | Discount | Brand | Availability | Stock Status
Western Digital 1TB Elements Portable External Hard Drive | ₹4450.00 | ₹6000.00 | 25.8% | Western Digital | Available | In Stock
Seagate Expansion 2TB External HDD USB 3.0 | ₹6299.00 | ₹8500.00 | 25.9% | Seagate | Available | In Stock
Toshiba Canvio Basics 1TB Portable External Hard Drive | ₹4199.00 | ₹5500.00 | 23.7% | Toshiba | Available | In Stock
```
