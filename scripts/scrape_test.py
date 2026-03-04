"""
Micro-Prototype: Scrape test UWindsor pages to Markdown.
Reads URLs from data/test_urls.txt and saves clean Markdown files to data/raw_text/.
Uses Crawl4AI with content filtering to remove navigation noise.
"""

import os
import re
import asyncio
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEST_URLS_FILE = os.path.join(BASE_DIR, "data", "test_urls.txt")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "raw_text")


def url_to_filename(url: str) -> str:
    """Convert a URL to a safe filename."""
    name = url.replace("https://", "").replace("http://", "")
    name = name.replace("www.uwindsor.ca/", "")
    name = re.sub(r"[^a-zA-Z0-9]", "_", name)
    name = re.sub(r"_+", "_", name).strip("_")
    return f"{name}.md"


def clean_markdown(md_text: str) -> str:
    """Remove navigation, footer, and other noise from scraped Markdown."""
    lines = md_text.split("\n")
    clean_lines = []
    skip_patterns = [
        "Skip to main content",
        "QUICK LINKS",
        "Back to Top",
        "FUTURE STUDENTS",
        "ask.UWindsor",
        "GIVE TO UWINDSOR",
        "Follow us on",
        "Emergency and",
        "Crisis Services",
        "UWindsor Shield",
        "UWindsor Logo",
        "Terms & Conditions",
        "University Bylaws",
        "Manage UWin Account",
        "News Services for Media",
        "UWindsor mobile apps",
        "MENU",
        "CLOSE",
        "Enter the terms you wish to search for",
        "![Home]",
        "![UWindsor",
        "share us on",
        "Share us on",
    ]

    in_nav_section = False

    for line in lines:
        stripped = line.strip()

        # Skip empty lines at the start
        if not clean_lines and not stripped:
            continue

        # Skip lines that match noise patterns
        if any(pattern.lower() in stripped.lower() for pattern in skip_patterns):
            continue

        # Skip image-only lines that are site chrome
        if stripped.startswith("[![") and ("subscribe" in stripped.lower() or "ical" in stripped.lower()):
            continue

        # Skip social share links
        if stripped.startswith("* [") and ("share" in stripped.lower() or "post" in stripped.lower()):
            if "facebook" in stripped.lower() or "twitter" in stripped.lower() or "linkedin" in stripped.lower():
                continue

        clean_lines.append(line)

    result = "\n".join(clean_lines).strip()

    # Remove excessive blank lines
    result = re.sub(r"\n{4,}", "\n\n\n", result)

    return result


async def scrape_urls():
    """Scrape all test URLs and save as Markdown files."""

    # Read test URLs
    with open(TEST_URLS_FILE, "r") as f:
        urls = [line.strip() for line in f if line.strip()]

    print(f"Found {len(urls)} URLs to scrape.")
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Configure the crawler with longer timeout
    browser_config = BrowserConfig(headless=True)
    crawler_config = CrawlerRunConfig(
        page_timeout=60000,       # 60 second timeout per page
        wait_until="networkidle",  # Wait for page to fully load
    )

    async with AsyncWebCrawler(config=browser_config) as crawler:
        for url in urls:
            print(f"\nScraping: {url}")
            try:
                result = await crawler.arun(url=url, config=crawler_config)

                if result.success and result.markdown:
                    # Clean the markdown
                    cleaned = clean_markdown(result.markdown)
                    filename = url_to_filename(url)
                    filepath = os.path.join(OUTPUT_DIR, filename)

                    # Add source URL as header
                    content = f"<!-- source_url: {url} -->\n\n{cleaned}"

                    with open(filepath, "w", encoding="utf-8") as f:
                        f.write(content)

                    print(f"  ✅ Saved: {filename}")
                    print(f"     Raw: {len(result.markdown)} chars -> Cleaned: {len(cleaned)} chars")
                else:
                    print(f"  ❌ Failed: No content returned")
                    if result.error_message:
                        print(f"     Error: {result.error_message}")

            except Exception as e:
                print(f"  ❌ Error scraping {url}: {e}")

    # Summary
    saved_files = os.listdir(OUTPUT_DIR)
    md_files = [f for f in saved_files if f.endswith(".md")]
    print(f"\n{'='*50}")
    print(f"Scraping complete!")
    print(f"Total URLs: {len(urls)}")
    print(f"Files saved: {len(md_files)}")
    print(f"Output dir: {OUTPUT_DIR}")
    for f in md_files:
        size = os.path.getsize(os.path.join(OUTPUT_DIR, f))
        print(f"  - {f} ({size:,} bytes)")


if __name__ == "__main__":
    asyncio.run(scrape_urls())
