#!/usr/bin/env python3
"""
Compare forecaster scores across Metaculus tournaments.

Fetches scores for multiple forecasters across tournaments and generates
comparison CSVs, visualizations, and identifies strengths/weaknesses.
"""

import argparse
import json
import os
import time
from collections import defaultdict
from typing import Dict, List, Set, Tuple

import pandas as pd
import requests
import matplotlib.pyplot as plt
import seaborn as sns


# Tournament configurations
TOURNAMENTS = [
    "minibench-2025-09-29",  # Only using this tournament
]

# Forecaster configurations
FORECASTERS = {
    "delpy": 274240,
    "metac-o4-mini-high+asknews": 269789,
    "metac-o4-mini+asknews": 269790,
}

# Display names for visualizations
DISPLAY_NAMES = {
    "delpy": "finetuned o4-mini",
    "metac-o4-mini-high+asknews": "o4-mini-high",
    "metac-o4-mini+asknews": "o4-mini",
}

BASE_URL = "https://www.metaculus.com"


def get_tournament_questions(tournament_slug: str, token: str = None) -> List[Dict]:
    """Fetch all questions from a tournament."""
    headers = {"Authorization": f"Token {token}"} if token else {}
    url = f"{BASE_URL}/api/posts/"

    params = {
        "tournaments": tournament_slug,
        "limit": 100,
    }

    all_questions = []
    page = 1

    while url:
        print(f"  Fetching questions from {tournament_slug} (page {page})...")
        time.sleep(1)  # Rate limiting

        try:
            resp = requests.get(url, params=params, headers=headers, timeout=30)
            resp.raise_for_status()
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:
                print(f"    Rate limited, waiting 10 seconds...")
                time.sleep(10)
                continue
            raise

        data = resp.json()
        results = data.get("results", [])

        if not results:
            break

        all_questions.extend(results)

        # Check for pagination
        url = data.get("next")
        params = {}  # Clear params for next page (URL already has them)
        page += 1

        # Safety check - tournaments shouldn't have more than 500 questions
        if page > 10:
            print(f"    Warning: Stopping at page {page} (safety limit)")
            break

    return all_questions


def get_user_scores(user_id: int, token: str = None) -> List[Dict]:
    """Fetch all scores for a user."""
    headers = {"Authorization": f"Token {token}"} if token else {}
    url = f"{BASE_URL}/api/users/{user_id}/"

    print(f"  Fetching scores for user {user_id}...")
    time.sleep(1)  # Rate limiting

    try:
        resp = requests.get(url, headers=headers, timeout=30)
        resp.raise_for_status()
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 429:
            print(f"    Rate limited, waiting 10 seconds...")
            time.sleep(10)
            resp = requests.get(url, headers=headers, timeout=30)
            resp.raise_for_status()
        else:
            raise

    data = resp.json()
    return data.get("score_scatter_plot", [])


def main():
    parser = argparse.ArgumentParser(
        description="Compare forecaster scores across Metaculus tournaments"
    )
    parser.add_argument(
        "--output",
        default="results/forecaster_comparison",
        help="Output directory for results",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=5,
        help="Number of top wins/losses to identify",
    )

    args = parser.parse_args()

    # Get METACULUS_TOKEN from environment
    token = os.getenv("METACULUS_TOKEN")
    if not token:
        print("Warning: METACULUS_TOKEN not found. API may be rate-limited.")

    # Create output directory
    os.makedirs(args.output, exist_ok=True)

    print("=" * 80)
    print("METACULUS FORECASTER COMPARISON")
    print("=" * 80)

    # Step 1: Fetch tournament questions
    print("\n[1/4] Fetching tournament questions...")
    tournament_questions = {}
    all_question_ids = set()

    for tournament in TOURNAMENTS:
        questions = get_tournament_questions(tournament, token)
        tournament_questions[tournament] = {q["id"]: q for q in questions}
        all_question_ids.update(q["id"] for q in questions)
        print(f"  {tournament}: {len(questions)} questions")

    print(f"\n  Total unique questions: {len(all_question_ids)}")

    # Step 2: Fetch user scores
    print("\n[2/4] Fetching forecaster scores...")
    forecaster_scores = {}

    for name, user_id in FORECASTERS.items():
        scores = get_user_scores(user_id, token)
        # Create lookup by question ID
        forecaster_scores[name] = {s["post_id"]: s for s in scores}
        print(f"  {name}: {len(scores)} total scores")

    # Step 3: Match scores across forecasters
    print("\n[3/4] Matching scores...")

    # Find questions where all forecasters have scores
    common_question_ids = set(forecaster_scores[list(FORECASTERS.keys())[0]].keys())
    for name in list(FORECASTERS.keys())[1:]:
        common_question_ids &= set(forecaster_scores[name].keys())

    # Filter to tournament questions
    common_question_ids &= all_question_ids

    print(f"  Questions where all 3 forecasters have scores: {len(common_question_ids)}")

    # Build comparison data
    comparison_data = []

    for q_id in common_question_ids:
        # Find tournament
        tournament = None
        question_data = None
        for t, questions in tournament_questions.items():
            if q_id in questions:
                tournament = t
                question_data = questions[q_id]
                break

        if not question_data:
            continue

        # Get scores for all forecasters
        scores = {
            name: forecaster_scores[name][q_id]["score"]
            for name in FORECASTERS.keys()
        }

        # Get scores with display names
        finetuned_score = scores["delpy"]
        high_score = scores["metac-o4-mini-high+asknews"]
        mini_score = scores["metac-o4-mini+asknews"]

        row = {
            "tournament": tournament,
            "question_id": q_id,
            "question_url": f"{BASE_URL}/questions/{q_id}/",
            "question_title": question_data.get("title", ""),
            "question_type": question_data.get("question", {}).get("type", ""),
            "resolution": question_data.get("question", {}).get("resolution", ""),
            "finetuned_o4_mini_score": finetuned_score,
            "o4_mini_high_score": high_score,
            "o4_mini_score": mini_score,
            "finetuned_vs_high": finetuned_score - high_score,
            "finetuned_vs_mini": finetuned_score - mini_score,
            "finetuned_vs_best": finetuned_score - max(high_score, mini_score),
            "finetuned_vs_worst": finetuned_score - min(high_score, mini_score),
        }

        # Determine winner
        if finetuned_score > high_score and finetuned_score > mini_score:
            row["winner"] = "finetuned o4-mini"
        elif high_score > finetuned_score and high_score > mini_score:
            row["winner"] = "o4-mini-high"
        elif mini_score > finetuned_score and mini_score > high_score:
            row["winner"] = "o4-mini"
        else:
            row["winner"] = "tie"

        comparison_data.append(row)

    # Create DataFrame
    df = pd.DataFrame(comparison_data)
    df = df.sort_values("finetuned_vs_best", ascending=False)

    # Save to CSV
    csv_path = f"{args.output}/comparison.csv"
    df.to_csv(csv_path, index=False)
    print(f"\n  Saved comparison CSV: {csv_path}")

    # Step 4: Analysis and visualization
    print("\n[4/4] Generating analysis...")

    # Top wins for finetuned
    top_wins = df.nlargest(args.top_n, "finetuned_vs_best")
    print(f"\n  Top {args.top_n} Questions Where Finetuned O4-Mini Beat Others:")
    for idx, row in top_wins.iterrows():
        print(f"    {row['finetuned_vs_best']:+.1f} points - {row['question_url']}")
        print(f"      {row['question_title'][:80]}...")

    # Top losses for finetuned
    top_losses = df.nsmallest(args.top_n, "finetuned_vs_best")
    print(f"\n  Top {args.top_n} Questions Where Finetuned O4-Mini Lost Badly:")
    for idx, row in top_losses.iterrows():
        print(f"    {row['finetuned_vs_best']:+.1f} points - {row['question_url']}")
        print(f"      {row['question_title'][:80]}...")

    # Save top wins/losses to separate files
    wins_path = f"{args.output}/top_wins_finetuned.csv"
    losses_path = f"{args.output}/top_losses_finetuned.csv"
    top_wins.to_csv(wins_path, index=False)
    top_losses.to_csv(losses_path, index=False)
    print(f"\n  Saved top wins: {wins_path}")
    print(f"  Saved top losses: {losses_path}")

    # Create visualization
    print("\n  Creating visualization...")

    fig, axes = plt.subplots(2, 2, figsize=(16, 12))

    # Plot 1: Average scores comparison (bar chart)
    ax = axes[0, 0]
    avg_scores = {
        'finetuned o4-mini': df['finetuned_o4_mini_score'].mean(),
        'o4-mini-high': df['o4_mini_high_score'].mean(),
        'o4-mini': df['o4_mini_score'].mean(),
    }
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c']
    bars = ax.bar(avg_scores.keys(), avg_scores.values(), color=colors)
    ax.set_title(f"Average Peer Scores - {TOURNAMENTS[0]}", fontsize=14, fontweight='bold')
    ax.set_ylabel("Average Peer Score")
    ax.set_xlabel("Forecaster")
    ax.grid(True, alpha=0.3, axis='y')
    # Add value labels on bars
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.2f}',
                ha='center', va='bottom', fontweight='bold')
    plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha="right")

    # Plot 2: Score distribution comparison (box plot)
    ax = axes[0, 1]
    score_data = pd.DataFrame({
        "finetuned o4-mini": df["finetuned_o4_mini_score"],
        "o4-mini-high": df["o4_mini_high_score"],
        "o4-mini": df["o4_mini_score"],
    })
    bp = score_data.plot(kind="box", ax=ax, patch_artist=True)
    ax.set_title("Score Distribution by Forecaster")
    ax.set_ylabel("Peer Score")
    ax.grid(True, alpha=0.3, axis='y')

    # Plot 3: Win count comparison
    ax = axes[1, 0]
    win_counts = df["winner"].value_counts()
    colors_map = {
        'finetuned o4-mini': '#1f77b4',
        'o4-mini-high': '#ff7f0e',
        'o4-mini': '#2ca02c',
        'tie': '#d62728'
    }
    bar_colors = [colors_map.get(w, '#gray') for w in win_counts.index]
    bars = ax.bar(win_counts.index, win_counts.values, color=bar_colors)
    ax.set_title("Question Win Count")
    ax.set_xlabel("Winner")
    ax.set_ylabel("Number of Questions Won")
    ax.grid(True, alpha=0.3, axis='y')
    # Add value labels
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{int(height)}',
                ha='center', va='bottom', fontweight='bold')
    plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha="right")

    # Plot 4: Performance gap distribution
    ax = axes[1, 1]
    df["finetuned_vs_best"].plot(kind="hist", bins=30, ax=ax, edgecolor="black", alpha=0.7)
    ax.axvline(0, color="red", linestyle="--", linewidth=2, label="Break-even")
    ax.set_title("Finetuned O4-Mini Performance Gap vs Best Competitor")
    ax.set_xlabel("Score Difference (Finetuned - Best)")
    ax.set_ylabel("Frequency")
    ax.legend()
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    graph_path = f"{args.output}/comparison_analysis.png"
    plt.savefig(graph_path, dpi=300, bbox_inches="tight")
    print(f"  Saved visualization: {graph_path}")

    # Summary statistics
    print("\n" + "=" * 80)
    print("SUMMARY STATISTICS")
    print("=" * 80)

    print(f"\nTotal questions analyzed: {len(df)}")

    print("\nAverage peer scores:")
    print(f"  finetuned o4-mini: {df['finetuned_o4_mini_score'].mean():.2f}")
    print(f"  o4-mini-high: {df['o4_mini_high_score'].mean():.2f}")
    print(f"  o4-mini: {df['o4_mini_score'].mean():.2f}")

    print("\nWin rates:")
    win_rate = (df["winner"] == "finetuned o4-mini").sum() / len(df) * 100
    print(f"  finetuned o4-mini: {win_rate:.1f}%")
    win_rate = (df["winner"] == "o4-mini-high").sum() / len(df) * 100
    print(f"  o4-mini-high: {win_rate:.1f}%")
    win_rate = (df["winner"] == "o4-mini").sum() / len(df) * 100
    print(f"  o4-mini: {win_rate:.1f}%")

    print("\nPerformance gap:")
    avg_gap = df["finetuned_vs_best"].mean()
    print(f"  Finetuned vs Best Competitor: {avg_gap:+.2f} points average")

    print("\n" + "=" * 80)
    print("ANALYSIS COMPLETE")
    print("=" * 80)
    print(f"\nResults saved to: {args.output}/")
    print(f"  - comparison.csv: Full comparison data")
    print(f"  - top_wins_finetuned.csv: Top {args.top_n} questions where finetuned o4-mini excelled")
    print(f"  - top_losses_finetuned.csv: Top {args.top_n} questions where finetuned o4-mini struggled")
    print(f"  - comparison_analysis.png: Visualization of performance")


if __name__ == "__main__":
    main()
