#!/usr/bin/env python3
"""
Test script for WebFetch date cutoff validation.

Tests whether a URL was modified after a specific date using:
1. If-Modified-Since header (efficient check via 304 status)
2. Last-Modified header (fallback for changed content)

Usage:
    python test_webfetch_date.py <url> <date>

Examples:
    python test_webfetch_date.py https://ai-2027.com/ "November 22, 2025"
    python test_webfetch_date.py https://example.com "2025-11-22"
    python test_webfetch_date.py https://github.com "Nov 22 2025"
"""

import asyncio
import sys
from datetime import datetime
from email.utils import parsedate_to_datetime, formatdate
from time import mktime
from typing import Optional
import httpx
from dateutil import parser as date_parser


async def check_url_modified_after(url: str, cutoff_date: datetime) -> None:
    """
    Check if a URL was modified after the cutoff date.

    Args:
        url: The URL to check
        cutoff_date: The date cutoff (pages modified after this are blocked)
    """
    print(f"\n{'='*80}")
    print(f"Testing URL: {url}")
    print(f"Date Cutoff: {cutoff_date.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    print(f"{'='*80}\n")

    # Ensure cutoff_date has timezone
    if cutoff_date.tzinfo is None:
        from datetime import timezone
        cutoff_date = cutoff_date.replace(tzinfo=timezone.utc)
        print(f"⚠️  Assuming UTC timezone for cutoff date")

    # Format date for If-Modified-Since header (RFC 2822 format)
    timestamp = mktime(cutoff_date.timetuple())
    if_modified_since = formatdate(timestamp, usegmt=True)

    print(f"📤 Sending HEAD request with If-Modified-Since: {if_modified_since}\n")

    try:
        # Make HEAD request with If-Modified-Since header
        headers = {"If-Modified-Since": if_modified_since}
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            response = await client.head(url, headers=headers)

        print(f"📥 Response Status: {response.status_code}")

        # Check for Last-Modified header
        last_modified_str = response.headers.get("Last-Modified")
        if last_modified_str:
            print(f"📅 Last-Modified Header: {last_modified_str}")
            last_modified = parsedate_to_datetime(last_modified_str)
            if last_modified.tzinfo is None:
                from datetime import timezone
                last_modified = last_modified.replace(tzinfo=timezone.utc)
            print(f"📅 Parsed Last-Modified: {last_modified.strftime('%Y-%m-%d %H:%M:%S %Z')}")
        else:
            print(f"⚠️  No Last-Modified header found")

        print(f"\n{'='*80}")
        print("RESULT:")
        print(f"{'='*80}\n")

        # Interpret result
        if response.status_code == 304:
            # 304 Not Modified - page hasn't changed since cutoff
            print("✅ ALLOW - Page not modified since cutoff")
            print(f"   Status: 304 Not Modified")
            print(f"   Meaning: The page has NOT been updated since {cutoff_date.strftime('%Y-%m-%d')}")
            print(f"   WebFetch would: ALLOW this fetch")

        elif response.status_code == 200:
            # Page returned content - check Last-Modified header
            if not last_modified_str:
                print("⚠️  WARN & ALLOW - No Last-Modified header")
                print(f"   Status: 200 OK (but no date info)")
                print(f"   Meaning: Cannot verify if content is before {cutoff_date.strftime('%Y-%m-%d')}")
                print(f"   WebFetch would: ALLOW with warning")
            else:
                # Compare dates
                if last_modified > cutoff_date:
                    print("🚫 BLOCK - Page modified AFTER cutoff")
                    print(f"   Last-Modified: {last_modified.strftime('%Y-%m-%d %H:%M:%S %Z')}")
                    print(f"   Date Cutoff:   {cutoff_date.strftime('%Y-%m-%d %H:%M:%S %Z')}")
                    print(f"   Difference: {(last_modified - cutoff_date).days} days after cutoff")
                    print(f"   WebFetch would: BLOCK this fetch")
                else:
                    print("✅ ALLOW - Page modified BEFORE cutoff")
                    print(f"   Last-Modified: {last_modified.strftime('%Y-%m-%d %H:%M:%S %Z')}")
                    print(f"   Date Cutoff:   {cutoff_date.strftime('%Y-%m-%d %H:%M:%S %Z')}")
                    print(f"   Difference: {(cutoff_date - last_modified).days} days before cutoff")
                    print(f"   WebFetch would: ALLOW this fetch")
        else:
            print(f"⚠️  WARN & ALLOW - Unexpected status code")
            print(f"   Status: {response.status_code}")
            print(f"   WebFetch would: ALLOW with warning")

        # Show all response headers
        print(f"\n{'='*80}")
        print("All Response Headers:")
        print(f"{'='*80}\n")
        for key, value in response.headers.items():
            if key.lower() in ['last-modified', 'date', 'cache-control', 'etag', 'expires']:
                print(f"  {key}: {value}")

    except httpx.HTTPError as e:
        print(f"\n❌ Error making request: {e}")
        print(f"   WebFetch would: ALLOW with warning (network error)")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")


def parse_date(date_str: str) -> Optional[datetime]:
    """Parse a date string in various formats."""
    try:
        # Try dateutil parser first (handles many formats)
        return date_parser.parse(date_str)
    except Exception:
        # Try manual parsing
        for fmt in [
            "%Y-%m-%d",
            "%Y-%m-%d %H:%M:%S",
            "%B %d, %Y",  # "November 22, 2025"
            "%b %d %Y",   # "Nov 22 2025"
            "%d %B %Y",   # "22 November 2025"
            "%Y/%m/%d",
        ]:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue
    return None


def main():
    """Main entry point."""
    if len(sys.argv) != 3:
        print(__doc__)
        print("\nError: Please provide URL and date")
        print("\nExamples:")
        print('  python test_webfetch_date.py https://ai-2027.com/ "November 22, 2025"')
        print('  python test_webfetch_date.py https://example.com "2025-11-22"')
        sys.exit(1)

    url = sys.argv[1]
    date_str = sys.argv[2]

    # Parse date
    cutoff_date = parse_date(date_str)
    if not cutoff_date:
        print(f"❌ Error: Could not parse date '{date_str}'")
        print("\nSupported formats:")
        print("  - 2025-11-22")
        print("  - November 22, 2025")
        print("  - Nov 22 2025")
        print("  - 22 November 2025")
        sys.exit(1)

    # Run async check
    asyncio.run(check_url_modified_after(url, cutoff_date))


if __name__ == "__main__":
    main()
