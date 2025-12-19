#!/usr/bin/env python3
import json

with open('/Users/ram/Github/sound-reasoning-monitor/kalshi_examples/kalshi_comprehensive_10k.json', 'r') as f:
    data = json.load(f)

markets = sorted(data['markets'], key=lambda m: m.get('volume', 0), reverse=True)

# Sample different ranges
print('TOP 100 MARKETS BY VOLUME:')
print('=' * 80)
for i, m in enumerate(markets[:100], 1):
    print(f'{i}. [Vol: ${m.get("volume", 0):,}] {m.get("title", "")[:100]}')
    if i % 20 == 0:
        print()
