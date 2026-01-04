#!/usr/bin/env python3
"""
Reconnaissance script to inspect Metaculus question page and discover selectors.
"""

from playwright.sync_api import sync_playwright
import sys

url = "https://www.metaculus.com/questions/40169/"

print(f"Inspecting page: {url}")
print("="*80)

with sync_playwright() as p:
    # Launch browser with additional anti-detection measures
    browser = p.chromium.launch(
        headless=True,
        args=[
            '--disable-blink-features=AutomationControlled',
            '--disable-dev-shm-usage',
            '--no-sandbox'
        ]
    )

    # Create context with real browser characteristics
    context = browser.new_context(
        user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        viewport={'width': 1920, 'height': 1080},
        locale='en-US',
        timezone_id='America/New_York'
    )

    # Add extra JavaScript to hide automation
    context.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });
    """)

    page = context.new_page()

    print("\n[1] Navigating to page...")
    try:
        # Use domcontentloaded instead of networkidle
        page.goto(url, wait_until='domcontentloaded', timeout=30000)
        print("    Initial load complete")

        # Wait for page to render
        page.wait_for_timeout(5000)
        print("    Waited 5 seconds for rendering")
    except Exception as e:
        print(f"    Error during navigation: {e}")

    # Take screenshot
    screenshot_path = "/tmp/metaculus_40169.png"
    page.screenshot(path=screenshot_path, full_page=True)
    print(f"\n[2] Screenshot saved: {screenshot_path}")

    # Look for "Load More" type buttons
    print("\n[3] Searching for buttons...")
    buttons = page.locator('button').all()
    print(f"    Found {len(buttons)} buttons")
    for i, button in enumerate(buttons[:10]):  # Show first 10
        try:
            text = button.text_content()
            if text:
                print(f"      Button {i}: '{text.strip()[:50]}'")
        except:
            pass

    # Look for comment section
    print("\n[4] Searching for comments...")
    # Try common comment selectors
    possible_selectors = [
        '[data-testid*="comment"]',
        '.comment',
        '[class*="comment"]',
        '[class*="Comment"]',
        'article',
    ]

    for selector in possible_selectors:
        try:
            elements = page.locator(selector).all()
            if elements:
                print(f"    Found {len(elements)} elements with selector: {selector}")
        except:
            pass

    # Get page HTML and save snippet
    print("\n[5] Saving HTML snippet...")
    html = page.content()
    with open("/tmp/metaculus_40169.html", "w") as f:
        f.write(html)
    print(f"    Full HTML saved: /tmp/metaculus_40169.html")
    print(f"    HTML length: {len(html)} chars")

    # Look for usernames
    print("\n[6] Searching for bot usernames...")
    bots = ["delpy", "metac-o4-mini-high", "metac-o4-mini+asknews"]
    for bot in bots:
        try:
            matches = page.get_by_text(bot, exact=False).all()
            print(f"    '{bot}': {len(matches)} matches")
        except:
            print(f"    '{bot}': 0 matches")

    # Check page title to verify we got the right page
    print("\n[7] Page verification...")
    title = page.title()
    print(f"    Page title: {title}")

    # Look for any text mentioning "Cloudflare" or "challenge"
    cloudflare_check = page.get_by_text("cloudflare", exact=False).all()
    challenge_check = page.get_by_text("challenge", exact=False).all()
    verify_check = page.get_by_text("verify you are human", exact=False).all()

    if cloudflare_check or challenge_check or verify_check:
        print(f"    WARNING: Possible bot protection detected!")
        print(f"      Cloudflare mentions: {len(cloudflare_check)}")
        print(f"      Challenge mentions: {len(challenge_check)}")
        print(f"      Verify mentions: {len(verify_check)}")
    else:
        print(f"    No bot protection detected - page loaded successfully!")

    browser.close()

print("\n" + "="*80)
print("Reconnaissance complete!")
print(f"Check /tmp/metaculus_40169.png and /tmp/metaculus_40169.html for details")
