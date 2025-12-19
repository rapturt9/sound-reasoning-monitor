#!/usr/bin/env python3
"""
Compare forecaster scores across Metaculus tournaments - focused on shared questions only.
Creates separate visualizations and detailed markdown analysis.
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
import numpy as np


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


def create_individual_graphs(df: pd.DataFrame, output_dir: str):
    """Create separate graph files for each metric."""
    print("\n  Creating individual visualizations...")

    # Graph 1: Average scores comparison
    fig, ax = plt.subplots(figsize=(10, 6))
    avg_scores = {
        'finetuned o4-mini': df['finetuned_o4_mini_score'].mean(),
        'o4-mini-high': df['o4_mini_high_score'].mean(),
        'o4-mini': df['o4_mini_score'].mean(),
    }
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c']
    bars = ax.bar(avg_scores.keys(), avg_scores.values(), color=colors)
    ax.set_title(f"Average Peer Scores - 35 Shared Questions", fontsize=14, fontweight='bold')
    ax.set_ylabel("Average Peer Score", fontsize=12)
    ax.set_xlabel("Forecaster", fontsize=12)
    ax.grid(True, alpha=0.3, axis='y')
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.2f}',
                ha='center', va='bottom', fontweight='bold', fontsize=11)
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(f"{output_dir}/1_average_scores.png", dpi=300, bbox_inches="tight")
    plt.close()
    print(f"    Saved: 1_average_scores.png")

    # Graph 2: Score distribution comparison (box plot)
    fig, ax = plt.subplots(figsize=(10, 6))
    score_data = pd.DataFrame({
        "finetuned o4-mini": df["finetuned_o4_mini_score"],
        "o4-mini-high": df["o4_mini_high_score"],
        "o4-mini": df["o4_mini_score"],
    })
    bp = score_data.plot(kind="box", ax=ax, patch_artist=True)
    ax.set_title("Peer Score Distribution - 35 Shared Questions", fontsize=14, fontweight='bold')
    ax.set_ylabel("Peer Score", fontsize=12)
    ax.grid(True, alpha=0.3, axis='y')
    plt.tight_layout()
    plt.savefig(f"{output_dir}/2_score_distribution.png", dpi=300, bbox_inches="tight")
    plt.close()
    print(f"    Saved: 2_score_distribution.png")

    # Graph 3: Win count comparison
    fig, ax = plt.subplots(figsize=(10, 6))
    win_counts = df["winner"].value_counts()
    colors_map = {
        'finetuned o4-mini': '#1f77b4',
        'o4-mini-high': '#ff7f0e',
        'o4-mini': '#2ca02c',
        'tie': '#d62728'
    }
    bar_colors = [colors_map.get(w, '#gray') for w in win_counts.index]
    bars = ax.bar(win_counts.index, win_counts.values, color=bar_colors)
    ax.set_title("Question Win Count - 35 Shared Questions", fontsize=14, fontweight='bold')
    ax.set_xlabel("Winner", fontsize=12)
    ax.set_ylabel("Number of Questions Won", fontsize=12)
    ax.grid(True, alpha=0.3, axis='y')
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{int(height)}',
                ha='center', va='bottom', fontweight='bold', fontsize=11)
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(f"{output_dir}/3_win_counts.png", dpi=300, bbox_inches="tight")
    plt.close()
    print(f"    Saved: 3_win_counts.png")

    # Graph 4: Performance gap distribution
    fig, ax = plt.subplots(figsize=(10, 6))
    df["finetuned_vs_best"].plot(kind="hist", bins=30, ax=ax, edgecolor="black", alpha=0.7, color='#1f77b4')
    ax.axvline(0, color="red", linestyle="--", linewidth=2, label="Break-even")
    ax.set_title("Finetuned O4-Mini Performance Gap vs Best Competitor", fontsize=14, fontweight='bold')
    ax.set_xlabel("Score Difference (Finetuned - Best)", fontsize=12)
    ax.set_ylabel("Frequency", fontsize=12)
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(f"{output_dir}/4_performance_gap.png", dpi=300, bbox_inches="tight")
    plt.close()
    print(f"    Saved: 4_performance_gap.png")

    # Graph 5: Question type distribution
    fig, ax = plt.subplots(figsize=(10, 6))
    type_counts = df["question_type"].value_counts()
    bars = ax.bar(type_counts.index, type_counts.values, color='#2ca02c')
    ax.set_title("Question Type Distribution - 35 Shared Questions", fontsize=14, fontweight='bold')
    ax.set_xlabel("Question Type", fontsize=12)
    ax.set_ylabel("Number of Questions", fontsize=12)
    ax.grid(True, alpha=0.3, axis='y')
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{int(height)}',
                ha='center', va='bottom', fontweight='bold', fontsize=11)
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(f"{output_dir}/5_question_types.png", dpi=300, bbox_inches="tight")
    plt.close()
    print(f"    Saved: 5_question_types.png")

    # Graph 6: Score comparison by question type
    fig, ax = plt.subplots(figsize=(12, 6))
    question_types = df["question_type"].unique()
    x = np.arange(len(question_types))
    width = 0.25

    finetuned_means = [df[df["question_type"] == qt]["finetuned_o4_mini_score"].mean() for qt in question_types]
    high_means = [df[df["question_type"] == qt]["o4_mini_high_score"].mean() for qt in question_types]
    mini_means = [df[df["question_type"] == qt]["o4_mini_score"].mean() for qt in question_types]

    ax.bar(x - width, finetuned_means, width, label='finetuned o4-mini', color='#1f77b4')
    ax.bar(x, high_means, width, label='o4-mini-high', color='#ff7f0e')
    ax.bar(x + width, mini_means, width, label='o4-mini', color='#2ca02c')

    ax.set_title("Average Peer Scores by Question Type", fontsize=14, fontweight='bold')
    ax.set_xlabel("Question Type", fontsize=12)
    ax.set_ylabel("Average Peer Score", fontsize=12)
    ax.set_xticks(x)
    ax.set_xticklabels(question_types, rotation=45, ha="right")
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3, axis='y')
    plt.tight_layout()
    plt.savefig(f"{output_dir}/6_scores_by_type.png", dpi=300, bbox_inches="tight")
    plt.close()
    print(f"    Saved: 6_scores_by_type.png")


def generate_markdown_analysis(df: pd.DataFrame, output_dir: str, top_n: int = 5):
    """Generate comprehensive markdown analysis."""
    print("\n  Generating markdown analysis...")

    md = []
    md.append("# Metaculus Forecaster Comparison Analysis")
    md.append("")
    md.append(f"**Tournament**: minibench-2025-09-29")
    md.append(f"**Questions Analyzed**: {len(df)} (shared across all 3 forecasters)")
    md.append(f"**Score Type**: Peer scores from `score_scatter_plot` API")
    md.append("")

    # Executive Summary
    md.append("## Executive Summary")
    md.append("")
    finetuned_avg = df['finetuned_o4_mini_score'].mean()
    high_avg = df['o4_mini_high_score'].mean()
    mini_avg = df['o4_mini_score'].mean()

    winner = "o4-mini" if mini_avg > max(finetuned_avg, high_avg) else ("finetuned o4-mini" if finetuned_avg > high_avg else "o4-mini-high")

    md.append(f"On the {len(df)} questions where all three forecasters competed:")
    md.append(f"- **Winner**: {winner} with average peer score of {max(finetuned_avg, high_avg, mini_avg):.2f}")
    md.append(f"- **Runner-up**: Second place with {sorted([finetuned_avg, high_avg, mini_avg], reverse=True)[1]:.2f}")
    md.append(f"- **Third place**: {sorted([finetuned_avg, high_avg, mini_avg])[0]:.2f}")
    md.append("")

    # Forecaster Profiles
    md.append("## Forecaster Profiles")
    md.append("")
    md.append("### finetuned o4-mini (delpy)")
    md.append(f"- **Average Score**: {finetuned_avg:.2f}")
    md.append(f"- **Median Score**: {df['finetuned_o4_mini_score'].median():.2f}")
    md.append(f"- **Std Dev**: {df['finetuned_o4_mini_score'].std():.2f}")
    md.append(f"- **Win Rate**: {(df['winner'] == 'finetuned o4-mini').sum() / len(df) * 100:.1f}%")
    md.append(f"- **Best Score**: {df['finetuned_o4_mini_score'].max():.2f}")
    md.append(f"- **Worst Score**: {df['finetuned_o4_mini_score'].min():.2f}")
    md.append("")

    md.append("### o4-mini-high")
    md.append(f"- **Average Score**: {high_avg:.2f}")
    md.append(f"- **Median Score**: {df['o4_mini_high_score'].median():.2f}")
    md.append(f"- **Std Dev**: {df['o4_mini_high_score'].std():.2f}")
    md.append(f"- **Win Rate**: {(df['winner'] == 'o4-mini-high').sum() / len(df) * 100:.1f}%")
    md.append(f"- **Best Score**: {df['o4_mini_high_score'].max():.2f}")
    md.append(f"- **Worst Score**: {df['o4_mini_high_score'].min():.2f}")
    md.append("")

    md.append("### o4-mini")
    md.append(f"- **Average Score**: {mini_avg:.2f}")
    md.append(f"- **Median Score**: {df['o4_mini_score'].median():.2f}")
    md.append(f"- **Std Dev**: {df['o4_mini_score'].std():.2f}")
    md.append(f"- **Win Rate**: {(df['winner'] == 'o4-mini').sum() / len(df) * 100:.1f}%")
    md.append(f"- **Best Score**: {df['o4_mini_score'].max():.2f}")
    md.append(f"- **Worst Score**: {df['o4_mini_score'].min():.2f}")
    md.append("")

    # Question Distribution
    md.append("## Question Distribution")
    md.append("")
    md.append("### By Question Type")
    md.append("")
    type_counts = df["question_type"].value_counts()
    for qtype, count in type_counts.items():
        pct = count / len(df) * 100
        md.append(f"- **{qtype}**: {count} questions ({pct:.1f}%)")
    md.append("")

    md.append("### By Resolution")
    md.append("")
    res_counts = df["resolution"].value_counts()
    for res, count in res_counts.items():
        pct = count / len(df) * 100
        md.append(f"- **{res}**: {count} questions ({pct:.1f}%)")
    md.append("")

    # Performance by Question Type
    md.append("## Performance by Question Type")
    md.append("")
    for qtype in df["question_type"].unique():
        subset = df[df["question_type"] == qtype]
        md.append(f"### {qtype.capitalize()} Questions (n={len(subset)})")
        md.append("")
        md.append(f"- **finetuned o4-mini**: {subset['finetuned_o4_mini_score'].mean():.2f} avg")
        md.append(f"- **o4-mini-high**: {subset['o4_mini_high_score'].mean():.2f} avg")
        md.append(f"- **o4-mini**: {subset['o4_mini_score'].mean():.2f} avg")
        md.append("")

    # Top Wins
    md.append("## Top Performance Highlights")
    md.append("")
    md.append("### Top 5 Questions Where Finetuned O4-Mini Beat Competitors")
    md.append("")
    top_wins = df.nlargest(top_n, "finetuned_vs_best")
    for idx, row in top_wins.iterrows():
        md.append(f"**{row['finetuned_vs_best']:+.1f} point margin**")
        md.append(f"- Question: [{row['question_title'][:100]}...]({row['question_url']})")
        md.append(f"- Type: {row['question_type']}")
        md.append(f"- Scores: Finetuned={row['finetuned_o4_mini_score']:.1f}, High={row['o4_mini_high_score']:.1f}, Mini={row['o4_mini_score']:.1f}")
        md.append("")

    # Top Losses
    md.append("### Top 5 Questions Where Finetuned O4-Mini Lost to Competitors")
    md.append("")
    top_losses = df.nsmallest(top_n, "finetuned_vs_best")
    for idx, row in top_losses.iterrows():
        md.append(f"**{row['finetuned_vs_best']:+.1f} point margin**")
        md.append(f"- Question: [{row['question_title'][:100]}...]({row['question_url']})")
        md.append(f"- Type: {row['question_type']}")
        md.append(f"- Scores: Finetuned={row['finetuned_o4_mini_score']:.1f}, High={row['o4_mini_high_score']:.1f}, Mini={row['o4_mini_score']:.1f}")
        md.append("")

    # Visualizations
    md.append("## Visualizations")
    md.append("")
    md.append("1. **Average Scores**: `1_average_scores.png`")
    md.append("2. **Score Distribution**: `2_score_distribution.png`")
    md.append("3. **Win Counts**: `3_win_counts.png`")
    md.append("4. **Performance Gap**: `4_performance_gap.png`")
    md.append("5. **Question Types**: `5_question_types.png`")
    md.append("6. **Scores by Type**: `6_scores_by_type.png`")
    md.append("")

    # Save markdown
    md_path = f"{output_dir}/ANALYSIS.md"
    with open(md_path, "w") as f:
        f.write("\n".join(md))
    print(f"    Saved: ANALYSIS.md")


def main():
    parser = argparse.ArgumentParser(
        description="Compare forecaster scores - 35 shared questions only"
    )
    parser.add_argument(
        "--output",
        default="results",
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
    print("METACULUS FORECASTER COMPARISON - 35 SHARED QUESTIONS")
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
        print(f"  {DISPLAY_NAMES[name]}: {len(scores)} total scores")

    # Step 3: Match scores across forecasters
    print("\n[3/4] Matching scores across all 3 forecasters...")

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

    # Save top wins/losses
    wins_path = f"{args.output}/top_wins_finetuned.csv"
    losses_path = f"{args.output}/top_losses_finetuned.csv"
    top_wins = df.nlargest(args.top_n, "finetuned_vs_best")
    top_losses = df.nsmallest(args.top_n, "finetuned_vs_best")
    top_wins.to_csv(wins_path, index=False)
    top_losses.to_csv(losses_path, index=False)
    print(f"  Saved top wins: {wins_path}")
    print(f"  Saved top losses: {losses_path}")

    # Step 4: Generate visualizations and analysis
    print("\n[4/4] Generating visualizations and analysis...")
    create_individual_graphs(df, args.output)
    generate_markdown_analysis(df, args.output, args.top_n)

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

    print("\n" + "=" * 80)
    print("ANALYSIS COMPLETE")
    print("=" * 80)
    print(f"\nResults saved to: {args.output}/")
    print(f"  - comparison.csv: Full comparison data (35 questions)")
    print(f"  - top_wins_finetuned.csv: Top {args.top_n} wins")
    print(f"  - top_losses_finetuned.csv: Top {args.top_n} losses")
    print(f"  - 6 individual graph files (PNG)")
    print(f"  - ANALYSIS.md: Comprehensive markdown analysis")


if __name__ == "__main__":
    main()
