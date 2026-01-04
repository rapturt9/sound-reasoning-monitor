#!/usr/bin/env python3
"""
Enhanced reconnaissance script that clicks "Load more comments" and finds all bot comments.
"""

from playwright.sync_api import sync_playwright
import time

url = "https://www.metaculus.com/questions/40169/"

print(f"Inspecting page with comment loading: {url}")
print("="*80)

with sync_playwright() as p:
    # Launch browser with anti-detection measures
    browser = p.chromium.launch(
        headless=True,
        args=[
            '--disable-blink-features=AutomationControlled',
            '--disable-dev-shm-usage',
            '--no-sandbox'
        ]
    )

    context = browser.new_context(
        user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        viewport={'width': 1920, 'height': 1080},
        locale='en-US',
        timezone_id='America/New_York'
    )

    context.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });
    """)

    page = context.new_page()

    print("\n[1] Navigating to page...")
    page.goto(url, wait_until='domcontentloaded', timeout=30000)
    page.wait_for_timeout(5000)
    print("    Page loaded")

    # Click "Load more comments" repeatedly
    print("\n[2] Loading all comments...")
    clicks = 0
    max_clicks = 20  # Safety limit

    while clicks < max_clicks:
        try:
            # Look for "Load more comments" button
            load_more = page.get_by_text("Load more comments", exact=True)

            if load_more.is_visible():
                print(f"    Click {clicks + 1}: Loading more comments...")
                load_more.click()
                page.wait_for_timeout(2000)  # Wait for comments to load
                clicks += 1
            else:
                print(f"    No more comments to load (clicked {clicks} times)")
                break
        except Exception as e:
            print(f"    Finished loading (clicked {clicks} times) - {e}")
            break

    # Now search for all bot usernames
    print("\n[3] Searching for bot comments...")
    bots = {
        "delpy": 274240,
        "metac-o4-mini-high+asknews": 269789,
        "metac-o4-mini+asknews": 269790,
    }

    bot_findings = {}

    for bot_name, user_id in bots.items():
        print(f"\n  Searching for '{bot_name}'...")

        # Search by username text
        matches = page.get_by_text(bot_name, exact=False).all()
        print(f"    Found {len(matches)} text matches")

        if matches:
            bot_findings[bot_name] = {
                'found': True,
                'matches': len(matches)
            }

            # Try to extract comment content near the username
            # Look for the first match and get surrounding content
            try:
                first_match = matches[0]
                # Get the parent element which likely contains the full comment
                parent_text = first_match.evaluate("el => el.closest('[class*=\"comment\"], article')?.textContent || ''")
                print(f"    Sample text near username (first 200 chars):")
                print(f"    {parent_text[:200]}")
            except Exception as e:
                print(f"    Could not extract comment: {e}")
        else:
            bot_findings[bot_name] = {
                'found': False,
                'matches': 0
            }

    # Save final screenshot
    screenshot_path = "/tmp/metaculus_40169_full.png"
    page.screenshot(path=screenshot_path, full_page=True)
    print(f"\n[4] Full screenshot saved: {screenshot_path}")

    # Count total comments visible
    print("\n[5] Comment statistics...")

    # Try to count individual comments
    comment_selectors = [
        '[class*="comment"]',
        'article',
    ]

    for selector in comment_selectors:
        try:
            elements = page.locator(selector).all()
            if elements:
                print(f"    {selector}: {len(elements)} elements")
        except:
            pass

    # Get final HTML
    html = page.content()
    with open("/tmp/metaculus_40169_full.html", "w") as f:
        f.write(html)
    print(f"    Full HTML saved: /tmp/metaculus_40169_full.html ({len(html)} chars)")

    browser.close()

print("\n" + "="*80)
print("Summary:")
for bot_name, info in bot_findings.items():
    status = "FOUND" if info['found'] else "NOT FOUND"
    print(f"  {bot_name}: {status} ({info['matches']} matches)")

print("\nCheck /tmp/metaculus_40169_full.png and /tmp/metaculus_40169_full.html for details")
