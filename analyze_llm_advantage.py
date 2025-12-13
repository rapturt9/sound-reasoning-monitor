#!/usr/bin/env python3
"""
Analyze Kalshi markets to identify those with highest LLM forecasting advantage.
Focuses on top 200 markets by volume and scores them based on qualitative reasoning needs.
"""

import json
import re
from typing import Dict, List, Tuple
from dataclasses import dataclass

@dataclass
class MarketEvaluation:
    ticker: str
    title: str
    volume: int
    category: str
    llm_score: int
    rationale: str
    url: str

def load_markets(filepath: str) -> List[Dict]:
    """Load and return markets from JSON file."""
    with open(filepath, 'r') as f:
        data = json.load(f)
    return data['markets']

def is_sports_market(title: str, ticker: str) -> bool:
    """Detect if market is primarily sports-related."""
    sports_keywords = [
        'nfl', 'nba', 'mlb', 'nhl', 'nfl', 'soccer', 'football',
        'basketball', 'baseball', 'hockey', 'game', 'match',
        'playoffs', 'championship', 'world series', 'super bowl',
        'team', 'win', 'score', 'points scored'
    ]
    title_lower = title.lower()
    return any(kw in title_lower for kw in sports_keywords)

def is_simple_price_threshold(title: str) -> bool:
    """Detect if market is just a simple price threshold."""
    price_patterns = [
        r'btc.*price.*up.*15 mins',
        r'eth.*price.*up.*15 mins',
        r'price.*>\s*\$?\d+',
        r'above.*\$?\d+',
        r'below.*\$?\d+',
        r'reach.*\$?\d+',
    ]
    title_lower = title.lower()
    return any(re.search(pattern, title_lower) for pattern in price_patterns)

def is_political_personnel(title: str) -> bool:
    """Detect political/personnel decisions."""
    keywords = [
        'endorsement', 'endorse', 'nomination', 'nominate',
        'appointment', 'appoint', 'cabinet', 'secretary',
        'election', 'vote', 'senate', 'congress', 'president',
        'governor', 'mayor', 'confirm', 'confirmation',
        'resign', 'resignation', 'impeach', 'pardon'
    ]
    title_lower = title.lower()
    return any(kw in title_lower for kw in keywords)

def is_economic_synthesis(title: str) -> bool:
    """Detect markets requiring economic news synthesis."""
    keywords = [
        'fed', 'interest rate', 'inflation', 'cpi', 'gdp',
        'unemployment', 'recession', 'jobs report',
        'economy', 'tariff', 'trade', 'policy',
        'regulation', 'ban', 'law', 'bill'
    ]
    title_lower = title.lower()
    return any(kw in title_lower for kw in keywords)

def is_earnings_call(title: str) -> bool:
    """Detect corporate earnings call prediction markets."""
    keywords = ['earnings call', 'earnings conference', 'quarterly earnings']
    title_lower = title.lower()
    return any(kw in title_lower for kw in keywords)

def is_speech_statement(title: str) -> bool:
    """Detect public speech/statement prediction markets."""
    patterns = [
        'what will.*say during',
        'will.*mention',
        'remarks at',
        'speech',
        'statement',
        'press conference'
    ]
    title_lower = title.lower()
    return any(re.search(pattern, title_lower) for pattern in patterns)

def is_awards_subjective(title: str) -> bool:
    """Detect awards or subjective judgment markets."""
    keywords = [
        'best', 'winner', 'award', 'oscar', 'emmy', 'grammy',
        'game of the year', 'movie of the year'
    ]
    title_lower = title.lower()
    # Exclude sports "winner" markets
    if is_sports_market(title, ''):
        return False
    return any(kw in title_lower for kw in keywords)

def is_strategic_game_theoretic(title: str) -> bool:
    """Detect strategic/game-theoretic situations."""
    keywords = [
        'deal', 'agreement', 'negotiate', 'negotiation',
        'announce', 'announcement', 'statement',
        'strategy', 'plan', 'decision', 'approve', 'approval'
    ]
    title_lower = title.lower()
    return any(kw in title_lower for kw in keywords)

def is_rare_event(title: str) -> bool:
    """Detect rare events without clear historical patterns."""
    keywords = [
        'first time', 'unprecedented', 'historic',
        'record', 'highest ever', 'lowest ever',
        'breakthrough', 'discovery', 'launch'
    ]
    title_lower = title.lower()
    return any(kw in title_lower for kw in keywords)

def calculate_llm_advantage_score(market: Dict) -> Tuple[int, str]:
    """
    Calculate LLM advantage score (1-10) and provide rationale.

    High score (8-10): Requires qualitative reasoning, news synthesis
    Medium score (5-7): Mix of quantitative and qualitative
    Low score (1-4): Pure sports, simple price thresholds, pure quant
    """
    title = market['title']
    ticker = market.get('ticker', '')

    # Start with base score
    score = 5
    reasons = []

    # Strong penalties for low LLM advantage
    if is_sports_market(title, ticker):
        score = 2
        reasons.append("Sports betting (minimal LLM edge)")
        return score, "; ".join(reasons)

    if is_simple_price_threshold(title):
        score = 3
        reasons.append("Simple price threshold (low LLM edge)")
        return score, "; ".join(reasons)

    # High value categories (score 8-10)
    if is_political_personnel(title):
        score += 4
        reasons.append("Political/personnel decision (high qualitative reasoning)")

    if is_speech_statement(title):
        score += 3
        reasons.append("Public speech/statement prediction (requires context understanding)")

    if is_earnings_call(title):
        score += 3
        reasons.append("Corporate earnings call (requires business/market analysis)")

    if is_awards_subjective(title):
        score += 3
        reasons.append("Awards/subjective judgment (cultural/artistic reasoning)")

    # Medium value categories (score 5-7)
    if is_economic_synthesis(title):
        score += 2
        reasons.append("Economic news synthesis required")

    if is_strategic_game_theoretic(title):
        score += 2
        reasons.append("Strategic/game-theoretic elements")

    if is_rare_event(title):
        score += 2
        reasons.append("Rare event with limited historical data")

    # Cap score at 10
    score = min(10, max(1, score))

    rationale = "; ".join(reasons) if reasons else "Standard market"

    return score, rationale

def evaluate_markets(markets: List[Dict], top_n: int = 200) -> List[MarketEvaluation]:
    """Evaluate top N markets by volume for LLM advantage."""
    # Sort by volume
    sorted_markets = sorted(markets, key=lambda m: m.get('volume', 0), reverse=True)
    top_markets = sorted_markets[:top_n]

    evaluations = []
    for market in top_markets:
        score, rationale = calculate_llm_advantage_score(market)

        eval_obj = MarketEvaluation(
            ticker=market.get('ticker', ''),
            title=market.get('title', ''),
            volume=market.get('volume', 0),
            category=market.get('category', 'uncategorized'),
            llm_score=score,
            rationale=rationale,
            url=market.get('url', '')
        )
        evaluations.append(eval_obj)

    return evaluations

def save_top_candidates(evaluations: List[MarketEvaluation],
                        output_path: str,
                        min_score: int = 7,
                        max_n: int = 50):
    """Save top candidates by LLM advantage score (minimum score threshold)."""
    # Filter for high-scoring markets and sort by LLM score, then by volume
    high_scoring = [e for e in evaluations if e.llm_score >= min_score]
    sorted_evals = sorted(high_scoring,
                         key=lambda e: (e.llm_score, e.volume),
                         reverse=True)

    # Take top N from high-scoring markets
    top_candidates = sorted_evals[:max_n]

    with open(output_path, 'w') as f:
        f.write("=" * 80 + "\n")
        f.write("TOP KALSHI MARKETS FOR LLM FORECASTING ADVANTAGE\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"Analyzed top 200 markets by volume\n")
        f.write(f"Selected markets with LLM advantage score >= {min_score}/10\n")
        f.write(f"Total high-advantage markets found: {len(top_candidates)}\n\n")

        for i, eval_obj in enumerate(top_candidates, 1):
            f.write(f"\n{'=' * 80}\n")
            f.write(f"RANK #{i} | LLM SCORE: {eval_obj.llm_score}/10 | VOLUME: ${eval_obj.volume:,}\n")
            f.write(f"{'=' * 80}\n")
            f.write(f"Title: {eval_obj.title}\n")
            f.write(f"Ticker: {eval_obj.ticker}\n")
            f.write(f"Rationale: {eval_obj.rationale}\n")
            f.write(f"URL: {eval_obj.url}\n")

        # Summary statistics
        f.write("\n\n" + "=" * 80 + "\n")
        f.write("SUMMARY STATISTICS\n")
        f.write("=" * 80 + "\n")

        score_distribution = {}
        for eval_obj in top_candidates:
            score_distribution[eval_obj.llm_score] = score_distribution.get(eval_obj.llm_score, 0) + 1

        f.write("\nScore Distribution:\n")
        for score in sorted(score_distribution.keys(), reverse=True):
            f.write(f"  Score {score}: {score_distribution[score]} markets\n")

        total_volume = sum(e.volume for e in top_candidates)
        avg_volume = total_volume / len(top_candidates)
        f.write(f"\nTotal Volume: ${total_volume:,}\n")
        f.write(f"Average Volume: ${avg_volume:,.0f}\n")

def main():
    # Paths
    input_path = "/Users/ram/Github/sound-reasoning-monitor/kalshi_examples/kalshi_comprehensive_10k.json"
    output_path = "/Users/ram/Github/sound-reasoning-monitor/kalshi_examples/llm_advantage_candidates.txt"

    print("Loading markets...")
    markets = load_markets(input_path)
    print(f"Loaded {len(markets)} markets")

    print("\nEvaluating top 200 markets by volume...")
    evaluations = evaluate_markets(markets, top_n=200)

    print(f"\nSaving top candidates (score >= 7) to {output_path}...")
    save_top_candidates(evaluations, output_path, min_score=7, max_n=50)

    # Print preview
    print("\nTop 10 Markets by LLM Advantage Score:")
    print("-" * 80)
    sorted_evals = sorted(evaluations,
                         key=lambda e: (e.llm_score, e.volume),
                         reverse=True)

    for i, eval_obj in enumerate(sorted_evals[:10], 1):
        print(f"\n{i}. [Score: {eval_obj.llm_score}/10, Vol: ${eval_obj.volume:,}]")
        print(f"   {eval_obj.title}")
        print(f"   {eval_obj.rationale}")

    print("\n" + "=" * 80)
    print(f"Analysis complete! Results saved to:")
    print(f"  {output_path}")
    print("=" * 80)

if __name__ == "__main__":
    main()
