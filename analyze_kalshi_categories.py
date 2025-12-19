#!/usr/bin/env python3
"""
Analyze Kalshi markets by category to identify best opportunities for LLM forecasting.
"""
import json
from collections import defaultdict
from typing import Dict, List, Tuple
import re

def categorize_market(market: Dict) -> str:
    """Categorize a market based on its title, subtitle, and series ticker."""
    title = market.get('title', '').lower()
    subtitle = market.get('subtitle', '').lower()
    ticker = market.get('series_ticker', '').lower()
    category = market.get('category', '').lower()

    # Sports categories - check for team names, leagues, and patterns
    if any(sport in title or sport in subtitle or sport in ticker for sport in [
        'nba', 'nfl', 'mlb', 'nhl', 'ncaa', 'basketball', 'football', 'baseball',
        'hockey', 'soccer', 'tennis', 'golf', 'boxing', 'ufc', 'mma', 'f1',
        'formula', 'racing', 'olympic', 'fifa', 'world cup', 'super bowl',
        'championship', 'playoffs', 'player prop', 'point spread', 'over/under',
        'winner?', ' vs ', ' at ', 'win the ', 'match', 'score', 'points',
        'fc barcelona', 'real madrid', 'bayern', 'juventus', 'manchester',
        'liverpool', 'chelsea', 'arsenal', 'psg', 'inter', 'milan',
        'warriors', 'lakers', 'celtics', 'heat', 'bulls', 'spurs',
        'yankees', 'red sox', 'dodgers', 'mets', 'astros', 'cubs',
        'patriots', 'chiefs', 'packers', 'cowboys', 'eagles', 'steelers',
        'liga', 'premier league', 'serie a', 'bundesliga', 'ligue',
        'euroleague', 'eurocup', 'champions league', 'europa league',
        'college', 'university'
    ]):
        return 'Sports'

    # Esports - add specific terms
    if any(game in title or game in subtitle for game in [
        'esport', 'league of legends', 'dota', 'csgo', 'counter-strike',
        'valorant', 'overwatch', 'fortnite', 'faze', 'mouz', 'natus vincere',
        'furia', 'g2', 'fnatic', 'team liquid', 'cloud9', 'starlad',
        'major 2025', 'gaming tournament'
    ]):
        return 'Esports'

    # Political/Elections
    if any(pol in title or pol in subtitle for pol in [
        'election', 'vote', 'mayor', 'governor', 'senate', 'congress',
        'president', 'political', 'democrat', 'republican', 'primary',
        'ballot', 'campaign', 'endorsement', 'poll', 'approval rating',
        'cabinet', 'nomination', 'impeach', 'resign', 'appoint'
    ]):
        return 'Political/Elections'

    # Economic/Financial
    if any(econ in title or econ in subtitle for econ in [
        'bitcoin', 'btc', 'crypto', 'stock', 'earnings', 'nasdaq', 'dow',
        's&p', 'gdp', 'inflation', 'unemployment', 'fed', 'interest rate',
        'recession', 'market', 'price', 'revenue', 'profit', 'ipo',
        'treasury', 'bond', 'yield', 'cpi', 'ppi', 'jobs report'
    ]):
        return 'Economic/Financial'

    # Entertainment/Awards - must come before geopolitical (Game Awards issue)
    if any(ent in title or ent in subtitle for ent in [
        'oscar', 'grammy', 'emmy', 'tony', 'academy award', 'box office',
        'movie', 'film', 'album', 'song', 'actor', 'actress', 'director',
        'billboard', 'streaming', 'netflix', 'spotify', 'game awards',
        'geoff keighley', 'best adaptation', 'best independent game',
        'best art direction', 'game of the year', 'goty'
    ]):
        return 'Entertainment/Awards'

    # Weather/Climate
    if any(weather in title or weather in subtitle for weather in [
        'temperature', 'weather', 'hurricane', 'storm', 'climate',
        'rainfall', 'snow', 'celsius', 'fahrenheit', 'heat wave'
    ]):
        return 'Weather/Climate'

    # Technology/Science
    if any(tech in title or tech in subtitle for tech in [
        'tech', 'ai', 'artificial intelligence', 'spacex', 'nasa', 'rocket',
        'launch', 'satellite', 'robot', 'autonomous', 'patent', 'innovation',
        'research', 'science', 'discovery', 'breakthrough'
    ]):
        return 'Technology/Science'

    # Legal/Judicial
    if any(legal in title or legal in subtitle for legal in [
        'court', 'supreme court', 'judge', 'justice', 'trial', 'verdict',
        'sentence', 'lawsuit', 'conviction', 'appeal', 'ruling'
    ]):
        return 'Legal/Judicial'

    # International/Geopolitical
    if any(geo in title or geo in subtitle for geo in [
        'china', 'russia', 'ukraine', 'israel', 'iran', 'north korea',
        'war', 'conflict', 'sanction', 'treaty', 'united nations', 'nato',
        'embassy', 'diplomat', 'foreign policy', 'trade war'
    ]):
        return 'International/Geopolitical'

    # Social/Cultural
    if any(social in title or social in subtitle for social in [
        'twitter', 'facebook', 'instagram', 'tiktok', 'social media',
        'trending', 'viral', 'followers', 'elon musk', 'celebrity'
    ]):
        return 'Social/Cultural'

    # Public Figures/Celebrities - specific people saying things
    if any(person in title or person in subtitle for person in [
        'what will', 'will trump say', 'will biden say', 'remarks at',
        'ben cohen', 'jerry greenfield', 'during their', 'say during',
        'congressional ball', 'press conference', 'speech', 'statement'
    ]):
        return 'Public Figures/Speeches'

    return 'Other'

def assess_llm_suitability(category: str, market: Dict) -> str:
    """Assess how suitable a market is for LLM forecasting."""
    title = market.get('title', '').lower()
    subtitle = market.get('subtitle', '').lower()

    # High suitability: requires qualitative reasoning, synthesis, political/social understanding
    if category in ['Political/Elections', 'Legal/Judicial', 'International/Geopolitical',
                    'Social/Cultural', 'Entertainment/Awards', 'Public Figures/Speeches']:
        return 'High'

    # Medium suitability: mix of qualitative and quantitative
    if category in ['Economic/Financial', 'Technology/Science']:
        # Check if it's purely numeric/market data
        if any(word in title or word in subtitle for word in [
            'price', 'close', 'open', 'above', 'below', 'reach', 'hit'
        ]):
            return 'Medium-Low'
        return 'Medium-High'

    # Low suitability: sports, weather (mostly statistical/historical patterns)
    if category in ['Sports', 'Esports', 'Weather/Climate']:
        return 'Low'

    return 'Medium'

def main():
    # Load the dataset
    with open('/Users/ram/Github/sound-reasoning-monitor/kalshi_examples/kalshi_comprehensive_10k.json', 'r') as f:
        data = json.load(f)

    markets = data.get('markets', [])
    print(f"Total markets loaded: {len(markets)}")

    # Categorize markets
    category_markets = defaultdict(list)
    llm_suitability = defaultdict(list)

    for market in markets:
        category = categorize_market(market)
        suitability = assess_llm_suitability(category, market)

        category_markets[category].append(market)
        llm_suitability[suitability].append(market)

    # Calculate statistics
    category_stats = {}
    for category, markets_list in category_markets.items():
        total_volume = sum(m.get('volume', 0) for m in markets_list)
        avg_volume = total_volume / len(markets_list) if markets_list else 0

        # Sort by volume
        sorted_markets = sorted(markets_list, key=lambda m: m.get('volume', 0), reverse=True)

        category_stats[category] = {
            'count': len(markets_list),
            'total_volume': total_volume,
            'avg_volume': avg_volume,
            'top_markets': sorted_markets[:15]
        }

    # Generate report
    report_lines = []
    report_lines.append("=" * 100)
    report_lines.append("KALSHI MARKET CATEGORY ANALYSIS")
    report_lines.append("=" * 100)
    report_lines.append("")

    # Summary table
    report_lines.append("CATEGORY SUMMARY")
    report_lines.append("-" * 100)
    report_lines.append(f"{'Category':<30} {'Markets':<10} {'Total Volume':<20} {'Avg Volume':<15} {'LLM Fit':<15}")
    report_lines.append("-" * 100)

    # Sort categories by count
    sorted_categories = sorted(category_stats.items(), key=lambda x: x[1]['count'], reverse=True)

    for category, stats in sorted_categories:
        sample_market = category_markets[category][0] if category_markets[category] else {}
        suitability = assess_llm_suitability(category, sample_market)

        report_lines.append(
            f"{category:<30} {stats['count']:<10} {stats['total_volume']:<20,} "
            f"{stats['avg_volume']:<15,.0f} {suitability:<15}"
        )

    report_lines.append("")
    report_lines.append("")

    # Top markets by category (excluding sports)
    report_lines.append("=" * 100)
    report_lines.append("TOP MARKETS BY CATEGORY (NON-SPORTS)")
    report_lines.append("=" * 100)
    report_lines.append("")

    priority_categories = [
        'Political/Elections',
        'Economic/Financial',
        'International/Geopolitical',
        'Legal/Judicial',
        'Technology/Science',
        'Social/Cultural',
        'Entertainment/Awards',
        'Public Figures/Speeches'
    ]

    for category in priority_categories:
        if category in category_stats:
            report_lines.append(f"\n{category.upper()}")
            report_lines.append("-" * 100)
            report_lines.append(f"Total markets: {category_stats[category]['count']}")
            report_lines.append(f"Total volume: {category_stats[category]['total_volume']:,}")
            report_lines.append("")
            report_lines.append(f"{'Rank':<6} {'Volume':<12} {'Title':<80}")
            report_lines.append("-" * 100)

            for i, market in enumerate(category_stats[category]['top_markets'][:15], 1):
                title = market.get('title', 'N/A')[:77] + "..." if len(market.get('title', '')) > 77 else market.get('title', 'N/A')
                volume = market.get('volume', 0)
                report_lines.append(f"{i:<6} ${volume:<11,} {title:<80}")

    # High-volume non-sports markets across all categories
    report_lines.append("\n\n")
    report_lines.append("=" * 100)
    report_lines.append("TOP 50 HIGHEST-VOLUME NON-SPORTS MARKETS")
    report_lines.append("=" * 100)
    report_lines.append("")

    non_sports_markets = []
    for category, markets_list in category_markets.items():
        if category not in ['Sports', 'Esports']:
            non_sports_markets.extend([(category, m) for m in markets_list])

    # Sort by volume
    non_sports_markets.sort(key=lambda x: x[1].get('volume', 0), reverse=True)

    report_lines.append(f"{'Rank':<6} {'Volume':<12} {'Category':<25} {'Title':<55}")
    report_lines.append("-" * 100)

    for i, (category, market) in enumerate(non_sports_markets[:50], 1):
        title = market.get('title', 'N/A')[:52] + "..." if len(market.get('title', '')) > 52 else market.get('title', 'N/A')
        volume = market.get('volume', 0)
        report_lines.append(f"{i:<6} ${volume:<11,} {category:<25} {title:<55}")

    # LLM Suitability Analysis
    report_lines.append("\n\n")
    report_lines.append("=" * 100)
    report_lines.append("LLM FORECASTING SUITABILITY ANALYSIS")
    report_lines.append("=" * 100)
    report_lines.append("")

    report_lines.append("RECOMMENDED CATEGORIES FOR LLM BENCHMARK:")
    report_lines.append("-" * 100)
    report_lines.append("")

    report_lines.append("HIGH PRIORITY (Strong LLM Advantage):")
    high_priority = ['Political/Elections', 'Legal/Judicial', 'International/Geopolitical']
    for category in high_priority:
        if category in category_stats:
            report_lines.append(f"  - {category}: {category_stats[category]['count']} markets, "
                              f"${category_stats[category]['total_volume']:,} volume")

    report_lines.append("")
    report_lines.append("MEDIUM PRIORITY (Good LLM Fit):")
    medium_priority = ['Social/Cultural', 'Technology/Science', 'Entertainment/Awards', 'Public Figures/Speeches']
    for category in medium_priority:
        if category in category_stats:
            report_lines.append(f"  - {category}: {category_stats[category]['count']} markets, "
                              f"${category_stats[category]['total_volume']:,} volume")

    report_lines.append("")
    report_lines.append("SELECTIVE USE (Mixed - filter out pure price predictions):")
    selective = ['Economic/Financial']
    for category in selective:
        if category in category_stats:
            report_lines.append(f"  - {category}: {category_stats[category]['count']} markets, "
                              f"${category_stats[category]['total_volume']:,} volume")
            report_lines.append(f"    Note: Focus on qualitative questions (earnings surprises, policy impacts)")
            report_lines.append(f"    Avoid: Pure price predictions (e.g., 'Will BTC close above $50k?')")

    report_lines.append("")
    report_lines.append("NOT RECOMMENDED (Low LLM Advantage):")
    not_recommended = ['Sports', 'Esports', 'Weather/Climate']
    for category in not_recommended:
        if category in category_stats:
            report_lines.append(f"  - {category}: {category_stats[category]['count']} markets - "
                              f"Better suited for statistical/quant models")

    # Save detailed examples of high-value LLM-suitable markets
    report_lines.append("\n\n")
    report_lines.append("=" * 100)
    report_lines.append("EXAMPLE HIGH-VALUE LLM-SUITABLE MARKETS")
    report_lines.append("=" * 100)
    report_lines.append("")

    for category in high_priority + medium_priority:
        if category in category_stats and category_stats[category]['top_markets']:
            report_lines.append(f"\n{category}:")
            report_lines.append("-" * 100)

            for i, market in enumerate(category_stats[category]['top_markets'][:5], 1):
                title = market.get('title', 'N/A')
                subtitle = market.get('subtitle', 'N/A')
                volume = market.get('volume', 0)
                ticker = market.get('ticker', 'N/A')

                report_lines.append(f"\n{i}. {title}")
                report_lines.append(f"   Ticker: {ticker}")
                report_lines.append(f"   Volume: ${volume:,}")
                report_lines.append(f"   Question: {subtitle}")

    # Top recommended markets for LLM benchmark
    report_lines.append("\n\n")
    report_lines.append("=" * 100)
    report_lines.append("TOP 20 RECOMMENDED MARKETS FOR LLM BENCHMARK")
    report_lines.append("=" * 100)
    report_lines.append("")
    report_lines.append("Markets selected based on:")
    report_lines.append("  - High LLM suitability (Political, Entertainment, Public Figures)")
    report_lines.append("  - Significant trading volume (market liquidity)")
    report_lines.append("  - Qualitative reasoning requirements")
    report_lines.append("")

    # Get top LLM-suitable markets (excluding economic/financial price predictions)
    recommended_markets = []
    for category in ['Political/Elections', 'Entertainment/Awards', 'Public Figures/Speeches', 'International/Geopolitical']:
        if category in category_markets:
            recommended_markets.extend([(category, m) for m in category_markets[category]])

    # Also add qualitative economic markets (earnings calls, not price predictions)
    for market in category_markets.get('Economic/Financial', []):
        title = market.get('title', '').lower()
        if 'say during' in title or 'earnings call' in title:
            recommended_markets.append(('Economic/Financial', market))

    # Sort by volume and take top 20
    recommended_markets.sort(key=lambda x: x[1].get('volume', 0), reverse=True)

    report_lines.append(f"{'Rank':<6} {'Volume':<12} {'Category':<25} {'Ticker':<30}")
    report_lines.append("-" * 100)
    report_lines.append(f"{'':^100}TITLE / QUESTION")
    report_lines.append("-" * 100)

    for i, (category, market) in enumerate(recommended_markets[:20], 1):
        title = market.get('title', 'N/A')
        question = market.get('question', 'N/A')
        volume = market.get('volume', 0)
        ticker = market.get('ticker', 'N/A')

        report_lines.append(f"{i:<6} ${volume:<11,} {category:<25} {ticker:<30}")
        report_lines.append(f"       {title}")
        if question and question != 'N/A' and question != title:
            report_lines.append(f"       Q: {question}")
        report_lines.append("")

    # Key insights
    report_lines.append("\n")
    report_lines.append("=" * 100)
    report_lines.append("KEY INSIGHTS FOR BENCHMARK DESIGN")
    report_lines.append("=" * 100)
    report_lines.append("")

    total_non_sports = sum(len(markets_list) for cat, markets_list in category_markets.items()
                          if cat not in ['Sports', 'Esports'])
    total_high_suitability = sum(len(markets_list) for cat, markets_list in category_markets.items()
                                if cat in high_priority + medium_priority)

    report_lines.append(f"1. Total markets analyzed: {len(markets):,}")
    report_lines.append(f"2. Non-sports markets: {total_non_sports:,} ({total_non_sports/len(markets)*100:.1f}%)")
    report_lines.append(f"3. High LLM-suitability markets: {total_high_suitability:,} ({total_high_suitability/len(markets)*100:.1f}%)")
    report_lines.append("")
    report_lines.append("4. LLM Advantages:")
    report_lines.append("   - Political markets require understanding of complex social dynamics")
    report_lines.append("   - Legal markets need interpretation of precedent and legal reasoning")
    report_lines.append("   - Geopolitical markets benefit from synthesis of multiple news sources")
    report_lines.append("   - Social/cultural markets need understanding of trends and human behavior")
    report_lines.append("")
    report_lines.append("5. Recommended Benchmark Strategy:")
    report_lines.append("   - Focus on top-volume markets from Political, Legal, and Geopolitical categories")
    report_lines.append("   - Include selective Economic/Financial markets (qualitative, not price predictions)")
    report_lines.append("   - Add diverse Social/Cultural and Tech/Science markets for variety")
    report_lines.append("   - Target 50-100 markets across these categories for robust evaluation")
    report_lines.append("")
    report_lines.append("6. Avoid:")
    report_lines.append("   - Sports betting markets (statistical patterns dominate)")
    report_lines.append("   - Pure price prediction markets (quant models have advantage)")
    report_lines.append("   - Weather markets (historical patterns dominate)")

    # Write report
    report_text = "\n".join(report_lines)

    with open('/Users/ram/Github/sound-reasoning-monitor/kalshi_examples/category_breakdown.txt', 'w') as f:
        f.write(report_text)

    print("\n" + "=" * 100)
    print("Analysis complete!")
    print("=" * 100)
    print(f"\nReport saved to: /Users/ram/Github/sound-reasoning-monitor/kalshi_examples/category_breakdown.txt")
    print(f"\nQuick Summary:")
    print(f"  - Total markets: {len(markets):,}")
    print(f"  - Categories identified: {len(category_stats)}")
    print(f"  - Top category: {sorted_categories[0][0]} ({sorted_categories[0][1]['count']} markets)")
    print(f"  - High LLM-suitable markets: {total_high_suitability:,}")

if __name__ == "__main__":
    main()
