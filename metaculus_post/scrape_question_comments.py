#!/usr/bin/env python3
"""
Scrapes Metaculus question page for question details and bot comments.
"""

from playwright.sync_api import sync_playwright
import os
import sys
import re

def expand_comment(page, comment_locator):
    """
    Find and click expand button within a comment to load the full text.

    Args:
        page: Playwright page object
        comment_locator: Playwright locator for the comment element

    Returns:
        bool: True if expansion was successful, False otherwise
    """
    # First try to find the chevron-down SVG icon (most common expand indicator)
    try:
        # Look for SVG with chevron-down icon (fa-chevron-down class)
        chevron = comment_locator.locator('svg[data-icon="chevron-down"]').first
        if chevron.is_visible():
            print(f"      Found chevron-down icon, clicking to expand...")
            chevron.click()
            page.wait_for_timeout(1500)  # Wait for expansion animation
            return True
    except Exception as e:
        pass

    # Also try text-based expand buttons as fallback
    expand_patterns = [
        "Show more",
        "Read more",
        "See full comment",
        "Show full comment",
        "more"
    ]

    for pattern in expand_patterns:
        try:
            # Search for expand button within the comment
            expand_btn = comment_locator.get_by_text(pattern, exact=False).first
            if expand_btn.is_visible():
                print(f"      Found '{pattern}' button, clicking to expand...")
                expand_btn.click()
                page.wait_for_timeout(1500)  # Wait for expansion animation
                return True
        except Exception as e:
            continue

    return False

def scrape_metaculus_question(url):
    """Scrape a Metaculus question page and extract bot comments."""

    # Extract question ID from URL
    question_id_match = re.search(r'/questions/(\d+)/', url)
    if not question_id_match:
        print(f"Error: Could not extract question ID from URL: {url}")
        return None

    question_id = question_id_match.group(1)

    # Bot usernames and IDs to search for
    target_bots = {
        "delpy": 274240,
        "metac-o4-mini-high+asknews": 269789,
        "metac-o4-mini+asknews": 269790,
    }

    print(f"Scraping question {question_id}: {url}")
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

        # Navigate to page
        print("\n[1] Loading page...")
        page.goto(url, wait_until='domcontentloaded', timeout=30000)
        page.wait_for_timeout(5000)
        print("    Page loaded")

        # Extract question title
        print("\n[2] Extracting question details...")
        try:
            # Question title is in an h1 or large text element
            question_title = page.locator('h1').first.text_content() or page.title()
            print(f"    Question: {question_title[:100]}...")
        except:
            question_title = page.title()
            print(f"    Question (from title): {question_title[:100]}...")

        # Extract resolution
        try:
            # Look for "RESOLVED" text and nearby content
            resolution_element = page.get_by_text("RESOLVED", exact=False).first
            # Get parent container which should have the resolution value
            resolution_container = resolution_element.evaluate("el => el.closest('div').textContent")
            resolution = resolution_container.strip()
            print(f"    Resolution: {resolution}")
        except:
            resolution = "Unknown"
            print(f"    Resolution: Could not extract")

        # Extract community prediction
        try:
            # Look for percentage or prediction value
            community_pred = page.locator('text=/\\d+%/').first.text_content()
            print(f"    Community Prediction: {community_pred}")
        except:
            community_pred = "Unknown"
            print(f"    Community Prediction: Could not extract")

        # Load all comments by clicking "Load more"
        print("\n[3] Loading all comments...")
        clicks = 0
        max_clicks = 20

        while clicks < max_clicks:
            try:
                load_more = page.get_by_text("Load more comments", exact=True)
                if load_more.is_visible():
                    load_more.click()
                    page.wait_for_timeout(2000)
                    clicks += 1
                    print(f"    Clicked 'Load more' {clicks} times")
                else:
                    break
            except:
                break

        print(f"    Finished loading comments (clicked {clicks} times)")

        # Extract bot comments
        print("\n[4] Extracting bot comments...")
        bot_comments = {}

        for bot_name, user_id in target_bots.items():
            print(f"\n  Looking for '{bot_name}'...")

            try:
                # Find the link to the bot's profile
                profile_link = page.locator(f'a[href="/accounts/profile/{user_id}/"]').first

                if profile_link.is_visible():
                    print(f"    Found {bot_name}!")

                    # Get the comment ID to locate the comment container
                    comment_id = profile_link.evaluate("""
                        el => {
                            // Go up to find the comment div (has id like comment-XXXXX)
                            let current = el;
                            while (current && !current.id?.startsWith('comment-')) {
                                current = current.parentElement;
                            }
                            return current ? current.id : null;
                        }
                    """)

                    if comment_id:
                        # Get a locator for the comment container
                        comment_locator = page.locator(f'#{comment_id}')

                        # Try to expand the comment
                        expanded = expand_comment(page, comment_locator)
                        if not expanded:
                            print(f"      No expand button found (comment may already be full)")

                        # Extract text from the comment
                        comment_text = comment_locator.text_content()

                        # Clean up the text
                        comment_text = ' '.join(comment_text.split())

                        # Try to extract prediction and score from comment text
                        # Look for patterns like "50%" or "Score: X"
                        prediction = "Not found"
                        score = "Not found"

                        # Search for percentage
                        pct_match = re.search(r'(\d+(?:\.\d+)?%)', comment_text)
                        if pct_match:
                            prediction = pct_match.group(1)

                        # Search for score
                        score_match = re.search(r'[Ss]core[:\s]+([0-9.\-]+)', comment_text)
                        if score_match:
                            score = score_match.group(1)

                        bot_comments[bot_name] = {
                            'comment': comment_text,
                            'prediction': prediction,
                            'score': score
                        }

                        print(f"      Extracted comment ({len(comment_text)} chars)")
                        print(f"      Prediction: {prediction}")
                        print(f"      Score: {score}")
                    else:
                        print(f"    Could not find comment container for {bot_name}")
                        bot_comments[bot_name] = None
                else:
                    print(f"    {bot_name} not found on this page")
                    bot_comments[bot_name] = None

            except Exception as e:
                print(f"    Error extracting {bot_name}: {e}")
                bot_comments[bot_name] = None

        browser.close()

    # Generate markdown output
    print("\n[5] Generating markdown...")

    md_lines = []
    md_lines.append(f"# Question {question_id}")
    md_lines.append(f"\n**URL**: {url}")
    md_lines.append(f"\n## Question")
    md_lines.append(f"\n{question_title}")
    md_lines.append(f"\n## Resolution")
    md_lines.append(f"\n{resolution}")
    md_lines.append(f"\n## Community Prediction")
    md_lines.append(f"\n{community_pred}")

    # Add bot comments
    md_lines.append(f"\n## Bot Comments")

    for bot_name in target_bots.keys():
        md_lines.append(f"\n### {bot_name}")

        if bot_comments[bot_name]:
            data = bot_comments[bot_name]
            md_lines.append(f"\n**Prediction**: {data['prediction']}")
            md_lines.append(f"\n**Score**: {data['score']}")
            md_lines.append(f"\n**Comment**:")
            md_lines.append(f"\n{data['comment']}")
        else:
            md_lines.append(f"\n*No comment found for this bot*")

    md_content = "\n".join(md_lines)

    # Save to file
    output_dir = "metaculus_post/comments"
    os.makedirs(output_dir, exist_ok=True)

    output_path = f"{output_dir}/{question_id}.md"
    with open(output_path, "w") as f:
        f.write(md_content)

    print(f"\n    Saved to: {output_path}")
    print("\n" + "="*80)
    print("Done!")

    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scrape_question_comments.py <metaculus_url>")
        print("Example: python scrape_question_comments.py https://www.metaculus.com/questions/40169/")
        sys.exit(1)

    url = sys.argv[1]
    output_path = scrape_metaculus_question(url)

    if output_path:
        print(f"\nMarkdown file created: {output_path}")
