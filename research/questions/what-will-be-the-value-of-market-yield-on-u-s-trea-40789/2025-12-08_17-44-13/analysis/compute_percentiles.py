"""
Compute strictly increasing percentiles with 25 bps standard deviation
"""

import math

central = 4.6900  # Central estimate
std_dev = 0.0025  # 25 bps

z_scores = {
    "1": -3.090,
    "5": -1.645,
    "10": -1.282,
    "20": -0.842,
    "25": -0.674,
    "30": -0.524,
    "40": -0.253,
    "50": 0.0,
    "60": 0.253,
    "70": 0.524,
    "75": 0.674,
    "80": 0.842,
    "90": 1.282,
    "95": 1.645,
    "99": 3.090,
}

percentiles = {}
for p, z in z_scores.items():
    val = central + (z * std_dev)
    percentiles[p] = round(val, 4)

print("Percentile Distribution:")
print("=" * 50)
for p in ["1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]:
    print(f'{p:>2}th: {percentiles[p]:.4f}')

# Check strictly increasing
print("\nValidation:")
prev = None
is_increasing = True
for p in ["1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]:
    val = percentiles[p]
    if prev is not None and val <= prev:
        print(f"ERROR: {p}th ({val}) not > prev ({prev})")
        is_increasing = False
    prev = val

print(f"Strictly increasing: {is_increasing}")

print("\nJSON format:")
json_str = "{"
for p in ["1", "5", "10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]:
    json_str += f'"{p}": {percentiles[p]}, '
json_str = json_str.rstrip(', ') + "}"
print(json_str)
