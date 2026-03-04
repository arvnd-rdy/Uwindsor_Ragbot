"""
Phase 3.2: Mass Scraping to Markdown
Reads `data/gold_urls.txt` and uses Crawl4AI to extract the main content
from each page, saving it as a clean .md file in `data/raw_text/`.
Includes state tracking so it can resume if interrupted.
"""

import os
import asyncio
import re
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URLS_FILE = os.path.join(BASE_DIR, "data", "gold_urls.txt")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "raw_text")
PROGRESS_FILE = os.path.join(BASE_DIR, "data", "scrape_progress.txt")

os.makedirs(OUTPUT_DIR, exist_ok=True)

def get_scraped_urls():
    """Reads the progress file to see which URLs are already done."""
    if not os.path.exists(PROGRESS_FILE):
        return set()
    with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
        return set(line.strip() for line in f if line.strip())

def mark_url_scraped(url):
    """Appends a successfully scraped URL to the progress file."""
    with open(PROGRESS_FILE, "a", encoding="utf-8") as f:
        f.write(f"{url}\n")

def clean_markdown(md_text: str) -> str:
    """
    Cleans up the raw scraped markdown by removing common UWindsor
    navigation, footers, and junk patterns that Crawl4AI might grab.
    """
    if not md_text:
        return ""
        
    lines = md_text.split('\n')
    cleaned_lines = []
    
    # Simple heuristic to drop headers/footers based on keywords
    skip_keywords = [
        "Skip to main content",
        "Breadcrumb",
        "Primary Menu",
        "Search the university directory",
        "University of Windsor",
        "401 Sunset Avenue",
        "Contact Us",
        "Terms & Conditions",
        "Policies",
        "Privacy",
        "Emergency Services"
    ]
    
    for line in lines:
        # Check if line exactly matches or starts with common junk
        if any(line.strip() == k for k in skip_keywords) or \
           any(line.strip().startswith(k) for k in skip_keywords):
            continue
            
        # Drop excessive empty hyperlinks usually found in sidebars
        if re.match(r'^\[\s*\]\(.*\)$', line.strip()):
            continue
            
        cleaned_lines.append(line)
        
    # Remove excessive blank lines
    text = '\n'.join(cleaned_lines)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def sanitize_filename(url: str) -> str:
    """Converts a URL into a safe filename."""
    # Remove https://www.uwindsor.ca/
    name = url.replace("https://www.uwindsor.ca/", "")
    name = name.replace("http://www.uwindsor.ca/", "")
    if not name:
        name = "home"
    # Replace slashes and weird chars with underscores
    name = re.sub(r'[^a-zA-Z0-9]', '_', name)
    name = name.strip('_')
    return f"{name}.md"

async def scrape_urls():
    if not os.path.exists(URLS_FILE):
        print(f"❌ Cannot find {URLS_FILE}. Run Phase 3.1 filter script first.")
        return

    with open(URLS_FILE, "r", encoding="utf-8") as f:
        urls_to_scrape = [line.strip() for line in f if line.strip()]

    already_scraped = get_scraped_urls()
    pending_urls = [u for u in urls_to_scrape if u not in already_scraped]

    print(f"Total Gold URLs: {len(urls_to_scrape)}")
    print(f"Already Scraped: {len(already_scraped)}")
    print(f"Remaining URLs : {len(pending_urls)}")

    if not pending_urls:
        print("✅ All URLs have been scraped!")
        return

    print("\nStarting Crawler...")
    
    # Browser config: headed=False for background crawling
    browser_cfg = BrowserConfig(headless=True)
    # Crawler config: wait for network idle to ensure JS loads
    crawler_cfg = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        page_timeout=30000, 
        wait_until="networkidle" # Wait for the page to fully load
    )

    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        for i, url in enumerate(pending_urls, 1):
            print(f"[{i}/{len(pending_urls)}] Scraping: {url}")
            
            try:
                result = await crawler.arun(url=url, config=crawler_cfg)
                
                if result.success:
                    raw_md = result.markdown
                    clean_md = clean_markdown(raw_md)
                    
                    if len(clean_md) < 50:
                        print(f"  -> ⚠️ Warning: Page content extremely short. Skipping.")
                    else:
                        filename = sanitize_filename(url)
                        filepath = os.path.join(OUTPUT_DIR, filename)
                        
                        # Add a metadata header so the ingester knows where it came from
                        final_content = f"<!-- source_url: {url} -->\n\n{clean_md}"
                        
                        with open(filepath, "w", encoding="utf-8", errors="ignore") as f:
                            f.write(final_content)
                            
                        mark_url_scraped(url)
                        print(f"  -> ✓ Saved to {filename} ({len(clean_md)} chars)")
                else:
                    print(f"  -> ❌ Failed: {result.error_message}")
                    
            except Exception as e:
                print(f"  -> ❌ Exception: {str(e)}")
                
            # Sleep slightly between requests so we don't hammer the UWindsor server
            await asyncio.sleep(1)

    print("\n🎉 Mass scraping loop finished!")

if __name__ == "__main__":
    asyncio.run(scrape_urls())
