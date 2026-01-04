#!/usr/bin/env python3
"""
Batch scrape multiple Metaculus questions from CSV files.
"""

import csv
import os
import sys
from scrape_question_comments import scrape_metaculus_question

def read_urls_from_csv(csv_path):
    """Extract unique question URLs from CSV file."""
    urls = set()
    with open(csv_path, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get('question_url'):
                urls.add(row['question_url'])
    return urls

def main():
    # Read URLs from both CSV files
    csv_files = [
        'metaculus_post/results/top_losses_finetuned.csv',
        'metaculus_post/results/top_wins_finetuned.csv'
    ]

    all_urls = set()
    for csv_file in csv_files:
        if os.path.exists(csv_file):
            urls = read_urls_from_csv(csv_file)
            all_urls.update(urls)
            print(f"Found {len(urls)} URLs in {csv_file}")

    all_urls = sorted(all_urls)
    print(f"\nTotal unique URLs to scrape: {len(all_urls)}")
    print("="*80)

    # Scrape each URL
    success_count = 0
    error_count = 0

    for i, url in enumerate(all_urls, 1):
        print(f"\n[{i}/{len(all_urls)}] Processing: {url}")
        try:
            output_path = scrape_metaculus_question(url)
            if output_path:
                success_count += 1
                print(f"✓ Success: {output_path}")
            else:
                error_count += 1
                print(f"✗ Failed: {url}")
        except Exception as e:
            error_count += 1
            print(f"✗ Error: {e}")

    # Summary
    print("\n" + "="*80)
    print(f"Batch scraping complete!")
    print(f"  Success: {success_count}")
    print(f"  Errors:  {error_count}")
    print(f"  Total:   {len(all_urls)}")
    print("="*80)

if __name__ == "__main__":
    main()
