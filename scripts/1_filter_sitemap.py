"""
Phase 3.1: Filter the UWindsor Sitemap
Downloads the massive public sitemap from uwindsor.ca, parses the XML,
applies the Gold List strategy to remove junk/outdated URLs, and
outputs a clean list of 'Gold URLs' for bulk scraping.
"""

import os
import requests
import xml.etree.ElementTree as ET
from datetime import datetime

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_FILE = os.path.join(BASE_DIR, "data", "gold_urls.txt")

SITEMAP_URL = "https://www.uwindsor.ca/sitemap.xml"

# Gold List Rules
BLACKLIST_TERMS = [
    "/node/",            # CMS internal raw structures
    "/tags/",            # Taxonomy/category pages
    "/user/login",       # Authentication barriers
    "/logo/",            # Image assets
    "/news/",            # Volatile non-academic news
    "/dailynews/",       # More volatile news
    "/event-calendar/",  # Often thousands of old distinct event pages
]

CUTOFF_YEAR = 2024

def is_valid_url(url: str, last_mod_str: str) -> bool:
    """Check if a URL passes the Gold List filtering rules."""
    
    # 1. Check Blacklist Terms
    url_lower = url.lower()
    for term in BLACKLIST_TERMS:
        if term in url_lower:
            return False
            
    # 2. Check Freshness (Date Gate)
    if last_mod_str:
        try:
            # Sitemaps usually format as YYYY-MM-DD or YYYY-MM-DDThh:mm:ss
            date_part = last_mod_str[:10] 
            mod_date = datetime.strptime(date_part, "%Y-%m-%d")
            if mod_date.year < CUTOFF_YEAR:
                return False
        except ValueError:
            # If we can't parse the date, keep the URL just in case
            pass
            
    return True

def parse_sitemap_urls(xml_content, namespace):
    """Parses standard sitemap for url nodes"""
    root = ET.fromstring(xml_content)
    urls_nodes = root.findall('ns:url', namespace)
    if not urls_nodes:
        urls_nodes = root.findall('.//url')
    return urls_nodes

def fetch_and_filter_sitemap():
    print(f"Downloading sitemap index from: {SITEMAP_URL} ...")
    
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0"}
    
    try:
        response = requests.get(SITEMAP_URL, headers=headers, timeout=20)
        response.raise_for_status()
    except Exception as e:
        print(f"❌ Failed to fetch main sitemap: {e}")
        return

    print("Parsing XML structure...")
    root = ET.fromstring(response.content)
    namespace = {'ns': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
    
    # 1. Check if this is a sitemap index or a regular sitemap
    sitemap_nodes = root.findall('ns:sitemap', namespace)
    if not sitemap_nodes:
        sitemap_nodes = root.findall('.//sitemap')
        
    sitemap_urls = []
    if sitemap_nodes:
        print(f"Found a Sitemap Index with {len(sitemap_nodes)} sub-sitemaps.")
        for node in sitemap_nodes:
            loc = node.find('ns:loc', namespace)
            if loc is None:
                loc = node.find('loc')
            if loc is not None and loc.text:
                sitemap_urls.append(loc.text.strip())
    else:
        # It's a direct sitemap
        sitemap_urls.append(SITEMAP_URL)
        
    all_url_nodes = []
    
    # Fetch all underlying sitemaps
    for s_url in sitemap_urls:
        print(f"Fetching sub-sitemap: {s_url} ...")
        # Ensure it's https
        if s_url.startswith('http://'):
            s_url = s_url.replace('http://', 'https://')
            
        try:
            res = requests.get(s_url, headers=headers, timeout=20)
            res.raise_for_status()
            nodes = parse_sitemap_urls(res.content, namespace)
            all_url_nodes.extend(nodes)
            print(f"  -> Extracted {len(nodes)} URLs.")
        except Exception as e:
            print(f"  -> ❌ Failed to fetch sub-sitemap: {e}")
    
    total_raw = len(all_url_nodes)
    print(f"\nTotal raw URLs across all sitemaps: {total_raw}")
    
    gold_urls = []
    
    print(f"Applying filters (Dropping pre-{CUTOFF_YEAR} and blacklisted URLs)...")
    for node in all_url_nodes:
        loc_node = node.find('ns:loc', namespace)
        if loc_node is None:
            loc_node = node.find('loc')
            
        lastmod_node = node.find('ns:lastmod', namespace)
        if lastmod_node is None:
            lastmod_node = node.find('lastmod')
            
        if loc_node is not None and loc_node.text:
            url = loc_node.text.strip()
            last_mod = lastmod_node.text.strip() if lastmod_node is not None and lastmod_node.text else ""
            
            if is_valid_url(url, last_mod):
                gold_urls.append(url)
                
    # Save to disk
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for url in gold_urls:
            f.write(f"{url}\n")
            
    print("\n" + "="*40)
    print("SITEMAP FILTERING COMPLETE")
    print("="*40)
    print(f"Original URLs    : {total_raw:,}")
    print(f"URLs Dropped     : {total_raw - len(gold_urls):,}")
    print(f"Gold URLs Kept   : {len(gold_urls):,}")
    print(f"Saved to         : data/gold_urls.txt")

if __name__ == "__main__":
    fetch_and_filter_sitemap()
