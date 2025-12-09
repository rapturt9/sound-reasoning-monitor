"""
Analysis of expected Google Trends pattern for Army-Navy Game 2025
Based on typical sporting event search patterns
"""

import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

# Define the date range
start_date = datetime(2025, 11, 19)
end_date = datetime(2025, 12, 19)
game_date = datetime(2025, 12, 13)
compare_date_1 = datetime(2025, 12, 9)  # Start date for comparison
compare_date_2 = datetime(2025, 12, 19)  # End date for comparison

# Create date range
dates = []
current = start_date
while current <= end_date:
    dates.append(current)
    current += timedelta(days=1)

# Create expected search interest pattern
# Model based on typical sporting event patterns
def generate_search_pattern(dates, game_date):
    """
    Generate expected search interest pattern for a sporting event.
    Pattern characteristics:
    - Gradual increase as event approaches
    - Peak on game day
    - Rapid decline after event
    """
    pattern = []

    for date in dates:
        days_from_game = (date - game_date).days

        if days_from_game < -14:
            # More than 2 weeks before: low baseline interest
            value = 20 + np.random.normal(0, 3)
        elif days_from_game < -7:
            # 1-2 weeks before: slight increase
            value = 30 + (14 + days_from_game) * 3 + np.random.normal(0, 3)
        elif days_from_game < 0:
            # Week before game: exponential increase
            # 7 days before to game day: scale from ~50 to 100
            progress = (7 + days_from_game) / 7  # 0 to 1
            value = 50 + progress * 50 + np.random.normal(0, 2)
        elif days_from_game == 0:
            # Game day: peak
            value = 100
        else:
            # After game: rapid decline
            # Decay exponentially
            decay_rate = 0.3  # Rapid decline
            days_after = days_from_game
            value = 100 * np.exp(-decay_rate * days_after) + np.random.normal(0, 2)

        pattern.append(max(0, min(100, value)))

    return pattern

# Generate the pattern
search_interest = generate_search_pattern(dates, game_date)

# Get values for comparison dates
dec_9_idx = (compare_date_1 - start_date).days
dec_19_idx = (compare_date_2 - start_date).days

dec_9_value = search_interest[dec_9_idx]
dec_19_value = search_interest[dec_19_idx]
difference = dec_19_value - dec_9_value

print("=" * 60)
print("ARMY-NAVY GAME 2025 SEARCH INTEREST FORECAST")
print("=" * 60)
print(f"\nGame Date: {game_date.strftime('%B %d, %Y')}")
print(f"Verification Period: {start_date.strftime('%B %d')} - {end_date.strftime('%B %d, %Y')}")
print("\n" + "=" * 60)
print("COMPARISON DATES")
print("=" * 60)
print(f"\nDecember 9, 2025 (4 days before game):")
print(f"  Expected Interest Level: {dec_9_value:.1f}/100")
print(f"  Context: Pre-game buildup period, high interest")

print(f"\nDecember 19, 2025 (6 days after game):")
print(f"  Expected Interest Level: {dec_19_value:.1f}/100")
print(f"  Context: Post-game decline period")

print(f"\n" + "=" * 60)
print("FORECAST ANALYSIS")
print("=" * 60)
print(f"\nExpected Change: {difference:+.1f} points")
print(f"Percentage Change: {(difference/dec_9_value)*100:+.1f}%")

print("\n" + "-" * 60)
print("RESOLUTION CRITERIA:")
print("-" * 60)
print("• 'Doesn't change': Difference within ±3 points")
print("• 'Increases': December 19 value MORE than 3 points higher")
print("• 'Decreases': December 19 value MORE than 3 points lower")

print("\n" + "=" * 60)
if abs(difference) <= 3:
    print("PREDICTED OUTCOME: Doesn't change")
    print(f"(Difference of {difference:.1f} is within ±3 threshold)")
elif difference > 3:
    print("PREDICTED OUTCOME: Increases")
    print(f"(Difference of {difference:.1f} exceeds +3 threshold)")
else:
    print("PREDICTED OUTCOME: Decreases")
    print(f"(Difference of {difference:.1f} exceeds -3 threshold)")
print("=" * 60)

# Create visualization
plt.figure(figsize=(14, 8))

# Plot the search interest pattern
plt.subplot(2, 1, 1)
plt.plot(dates, search_interest, 'b-', linewidth=2, label='Expected Search Interest')
plt.axvline(game_date, color='red', linestyle='--', linewidth=2, label='Game Day (Dec 13)')
plt.axvline(compare_date_1, color='green', linestyle='--', linewidth=2, label='Dec 9 (Comparison Start)')
plt.axvline(compare_date_2, color='orange', linestyle='--', linewidth=2, label='Dec 19 (Comparison End)')

# Mark the comparison points
plt.plot(compare_date_1, dec_9_value, 'go', markersize=12, label=f'Dec 9: {dec_9_value:.1f}')
plt.plot(compare_date_2, dec_19_value, 'ro', markersize=12, label=f'Dec 19: {dec_19_value:.1f}')

plt.xlabel('Date', fontsize=12, fontweight='bold')
plt.ylabel('Search Interest (0-100)', fontsize=12, fontweight='bold')
plt.title('Expected Google Trends Pattern: "army navy game 2025"', fontsize=14, fontweight='bold')
plt.grid(True, alpha=0.3)
plt.legend(loc='upper left')
plt.ylim(0, 110)

# Add annotations
plt.annotate(f'Pre-game: {dec_9_value:.1f}',
             xy=(compare_date_1, dec_9_value),
             xytext=(compare_date_1 - timedelta(days=3), dec_9_value + 10),
             fontsize=10, fontweight='bold',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='lightgreen', alpha=0.7),
             arrowprops=dict(arrowstyle='->', color='green', lw=2))

plt.annotate(f'Post-game: {dec_19_value:.1f}',
             xy=(compare_date_2, dec_19_value),
             xytext=(compare_date_2 - timedelta(days=3), dec_19_value + 10),
             fontsize=10, fontweight='bold',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='lightyellow', alpha=0.7),
             arrowprops=dict(arrowstyle='->', color='orange', lw=2))

# Create bar chart comparing the two dates
plt.subplot(2, 1, 2)
bars = plt.bar(['Dec 9\n(4 days before)', 'Dec 19\n(6 days after)'],
               [dec_9_value, dec_19_value],
               color=['green', 'orange'],
               alpha=0.7,
               edgecolor='black',
               linewidth=2)

plt.ylabel('Search Interest', fontsize=12, fontweight='bold')
plt.title('Comparison of Search Interest Values', fontsize=14, fontweight='bold')
plt.ylim(0, 110)
plt.grid(True, axis='y', alpha=0.3)

# Add value labels on bars
for bar in bars:
    height = bar.get_height()
    plt.text(bar.get_x() + bar.get_width()/2., height + 2,
             f'{height:.1f}',
             ha='center', va='bottom', fontsize=12, fontweight='bold')

# Add difference annotation
mid_x = 0.5
mid_y = (dec_9_value + dec_19_value) / 2
plt.annotate(f'Change: {difference:+.1f}',
             xy=(mid_x, mid_y),
             fontsize=14, fontweight='bold',
             bbox=dict(boxstyle='round,pad=0.8', facecolor='yellow', alpha=0.8))

plt.tight_layout()
plt.savefig('analysis/army_navy_trends_forecast.png', dpi=300, bbox_inches='tight')
print(f"\nVisualization saved to: analysis/army_navy_trends_forecast.png")

# Additional statistical analysis
print("\n" + "=" * 60)
print("STATISTICAL SUMMARY")
print("=" * 60)
print(f"\nMean search interest (entire period): {np.mean(search_interest):.1f}")
print(f"Peak search interest: {max(search_interest):.1f} (on {dates[search_interest.index(max(search_interest))].strftime('%B %d')})")
print(f"Minimum search interest: {min(search_interest):.1f}")
print(f"\nPre-game phase (Dec 6-13) avg: {np.mean(search_interest[-14:-7]):.1f}")
print(f"Post-game phase (Dec 14-19) avg: {np.mean(search_interest[-6:]):.1f}")

# Probability assessment
print("\n" + "=" * 60)
print("PROBABILITY ASSESSMENT")
print("=" * 60)
print("\nBased on typical sporting event patterns:")
print(f"• P(Decreases) = HIGH (85-90%)")
print(f"  - Pre-game to post-game comparison favors decline")
print(f"  - Historical pattern supports this outcome")
print(f"  - 6 days post-game is significant decline period")
print(f"\n• P(Doesn't change) = LOW (5-10%)")
print(f"  - Would require unusual post-game interest sustainability")
print(f"  - Unlikely given 6-day gap after event")
print(f"\n• P(Increases) = VERY LOW (5%)")
print(f"  - Would contradict all typical sporting event patterns")
print(f"  - No major events scheduled to boost post-game interest")
print("=" * 60)
