import asyncio
import json
import os
import re
from datetime import datetime
from urllib.parse import urlparse, parse_qs

from playwright.async_api import async_playwright
from bs4 import BeautifulSoup

# --- Configuration ---
OUTPUT_DIR = "archived_links"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def extract_youtube_links(html_content):
    """Extracts YouTube links from HTML content (text and iframes)."""
    links = set()
    if not html_content:
        return links
    
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # 1. Direct links
    for a in soup.find_all('a', href=True):
        href = a['href']
        if 'youtube.com' in href or 'youtu.be' in href:
            links.add(href)

    # 2. Iframes
    for iframe in soup.find_all('iframe', src=True):
        src = iframe['src']
        if 'youtube.com' in src or 'youtu.be' in src:
            links.add(src)
            
    return links

def extract_links_from_post(post_data):
    """Parses a single post object from the Patreon API."""
    links = set()
    attributes = post_data.get('attributes', {})
    
    # A. Content HTML
    content_html = attributes.get('content', '')
    links.update(extract_youtube_links(content_html))
    
    # B. Embed data (often contains the main video if it's a video post)
    embed = attributes.get('embed')
    if embed:
        url = embed.get('url')
        if url and ('youtube.com' in url or 'youtu.be' in url):
            links.add(url)
            
    return links

async def fetch_all_posts(api_request_context, campaign_id, cookies):
    """
    Fetches all posts for a campaign using the internal API.
    We use the browser's request context to inherit cookies/headers.
    """
    all_posts = []
    cursor = None
    
    print(f"Starting to fetch posts for campaign {campaign_id}...")
    
    while True:
        # Construct API URL
        # Note: This mimics the internal API call Patreon uses.
        # We request specific fields to ensure we get content and dates.
        url = f"https://www.patreon.com/api/posts?include=campaign%2Caccess_rules%2Cattachments%2Caudio%2Cimages%2Cmedia%2Cpoll.choices%2Cpoll.current_user_responses.user%2Cpoll.current_user_responses.choice%2Cpoll.current_user_responses.poll%2Cuser%2Cuser_defined_tags&fields[post]=change_visibility_at%2Ccomment_count%2Ccontent%2Ccurrent_user_can_delete%2Ccurrent_user_can_view%2Ccurrent_user_has_liked%2Cembed%2Cimage%2Cis_paid%2Clike_count%2Cmin_cents_pledged_to_view%2Cpost_file%2Cpost_type%2Cpublished_at%2Cpatreon_url%2Cpatron_count%2Cpledge_url%2Cpost_level_suspension_removal_date%2Cpreview_asset_type%2Cthumbnail%2Ctitle%2Cupgrade_url%2Curl%2Cwas_posted_by_campaign_owner&filter[campaign_id]={campaign_id}&sort=-published_at&json-api-version=1.0"
        
        if cursor:
            url += f"&page[cursor]={cursor}"
            
        try:
            response = await api_request_context.get(url)
            if not response.ok:
                print(f"Error fetching posts: {response.status} {response.status_text}")
                break
                
            data = await response.json()
            posts = data.get('data', [])
            
            if not posts:
                break
                
            all_posts.extend(posts)
            print(f"Fetched {len(posts)} posts... (Total: {len(all_posts)})")
            
            # Get next cursor
            meta = data.get('meta', {})
            pagination = meta.get('pagination', {})
            cursors = pagination.get('cursors', {})
            cursor = cursors.get('next')
            
            if not cursor:
                print("Reached end of history.")
                break
                
            # Be nice to the API
            await asyncio.sleep(0.5)
            
        except Exception as e:
            print(f"Exception during fetch: {e}")
            break
            
    return all_posts

async def main():
    async with async_playwright() as p:
        # Launch browser (visible so user can login)
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(viewport={'width': 1280, 'height': 800})
        page = await context.new_page()
        
        print("=== PATREON ARCHIVER ===")
        print("1. Browser opened.")
        print("2. Please Log In to Patreon in the browser window.")
        print("3. Navigate to the creator's page you want to archive.")
        print("4. The script is waiting for you to load the creator's page...")

        # We wait for a specific network request that indicates we are on a creator's page
        # and loading posts. This request contains the 'campaign_id'.
        campaign_id_future = asyncio.Future()

        async def handle_request(request):
            if "api/posts" in request.url and "filter[campaign_id]" in request.url:
                # Extract campaign ID from URL
                parsed = urlparse(request.url)
                qs = parse_qs(parsed.query)
                c_id = qs.get('filter[campaign_id]', [None])[0]
                if c_id and not campaign_id_future.done():
                    campaign_id_future.set_result(c_id)

        page.on("request", handle_request)
        
        await page.goto("https://www.patreon.com/login")
        
        # Wait for the campaign ID to be captured (meaning user logged in and went to a page)
        print("Waiting for campaign ID detection...")
        campaign_id = await campaign_id_future
        print(f"\n>>> Detected Campaign ID: {campaign_id}")
        print(">>> Starting archival process in 5 seconds. You can minimize the browser now.")
        await asyncio.sleep(5)
        
        # Now we use the context to make API requests directly
        # We don't need to scroll the page anymore.
        posts = await fetch_all_posts(context.request, campaign_id, await context.cookies())
        
        print(f"\nProcessing {len(posts)} posts for links...")
        
        links_by_year = {}
        
        for post in posts:
            attrs = post.get('attributes', {})
            published_at = attrs.get('published_at')
            if not published_at:
                continue
                
            # Parse date (ISO 8601)
            try:
                dt = datetime.fromisoformat(published_at.replace('Z', '+00:00'))
                year = str(dt.year)
            except ValueError:
                year = "unknown"
            
            links = extract_links_from_post(post)
            
            if links:
                if year not in links_by_year:
                    links_by_year[year] = set()
                links_by_year[year].update(links)
        
        # Write to files
        print("\n=== RESULTS ===")
        for year, links in sorted(links_by_year.items()):
            filename = os.path.join(OUTPUT_DIR, f"links_{year}.txt")
            with open(filename, "w", encoding="utf-8") as f:
                for link in sorted(links):
                    f.write(link + "\n")
            print(f"Saved {len(links)} links to {filename}")
            
        print("\nDone! You can close the browser.")
        await asyncio.sleep(3) # Give user time to read
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
