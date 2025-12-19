#!/usr/bin/env python3
"""
Test scoring functions for all three question types.

Validates that:
1. Binary questions score correctly (yes/no resolutions)
2. Numeric questions score correctly (continuous values)
3. Multiple choice questions score correctly (option names)

Uses local JSON file with pre-fetched questions + resolutions.
"""

import json
from pathlib import Path
from src.backtesting import (
    binary_baseline_score,
    numeric_baseline_score,
    multiple_choice_baseline_score,
    clamp_prediction,
)


def test_binary_scoring():
    """Test binary question scoring."""
    print("\n" + "="*70)
    print("TESTING BINARY SCORING")
    print("="*70)

    # Test case 1: Correct prediction (YES resolution, predicted 0.8)
    score1 = binary_baseline_score(prediction=0.8, resolved_yes=True)
    print(f"\n✓ Correct prediction (YES, p=0.8): {score1:.2f}")
    assert score1 > 0, "Correct prediction should have positive score"

    # Test case 2: Wrong prediction (YES resolution, predicted 0.2)
    score2 = binary_baseline_score(prediction=0.2, resolved_yes=True)
    print(f"✓ Wrong prediction (YES, p=0.2): {score2:.2f}")
    assert score2 < 0, "Wrong prediction should have negative score"

    # Test case 3: Correct prediction (NO resolution, predicted 0.2)
    score3 = binary_baseline_score(prediction=0.2, resolved_yes=False)
    print(f"✓ Correct prediction (NO, p=0.2): {score3:.2f}")
    assert score3 > 0, "Correct prediction should have positive score"

    # Test case 4: Random prediction (50%)
    score4 = binary_baseline_score(prediction=0.5, resolved_yes=True)
    print(f"✓ Random prediction (YES, p=0.5): {score4:.2f}")
    assert abs(score4) < 1, "Random prediction should have score near 0"

    # Test case 5: Very confident and correct
    score5 = binary_baseline_score(prediction=0.999, resolved_yes=True)
    print(f"✓ Very confident + correct (YES, p=0.999): {score5:.2f}")
    assert score5 > 90, "Very confident correct should have high score"

    # Test case 6: Very confident but wrong
    score6 = binary_baseline_score(prediction=0.999, resolved_yes=False)
    print(f"✓ Very confident + wrong (NO, p=0.999): {score6:.2f}")
    assert score6 < -800, "Very confident wrong should have very negative score"

    print("\n✅ BINARY SCORING TESTS PASSED")
    return True


def test_numeric_scoring():
    """Test numeric question scoring."""
    print("\n" + "="*70)
    print("TESTING NUMERIC SCORING")
    print("="*70)

    # Create percentiles dict for a range 0-100
    # Predicting 50 ± 10 (10th-90th: 40-60)
    percentiles = {
        "1": 20, "5": 30, "10": 35, "20": 40, "25": 42, "30": 44, "40": 47,
        "50": 50, "60": 53, "70": 56, "75": 58, "80": 60, "90": 65, "95": 70, "99": 80
    }

    lower_bound = 0
    upper_bound = 100

    # Test case 1: Resolution at median (perfect)
    score1 = numeric_baseline_score(percentiles, 50.0, lower_bound, upper_bound)
    print(f"\n✓ Resolution at median (50): {score1:.2f}")
    assert score1 > 0, "Resolution near median should have positive score"

    # Test case 2: Resolution in 25th-75th range (good)
    score2 = numeric_baseline_score(percentiles, 55.0, lower_bound, upper_bound)
    print(f"✓ Resolution in 25th-75th range (55): {score2:.2f}")
    assert score2 > 0, "Resolution in central range should have positive score"

    # Test case 3: Resolution in tail (poor)
    score3 = numeric_baseline_score(percentiles, 10.0, lower_bound, upper_bound)
    print(f"✓ Resolution in tail (10): {score3:.2f}")
    assert score3 < 0, "Resolution in tail should have negative score"

    # Test case 4: Resolution way outside range (very poor)
    score4 = numeric_baseline_score(percentiles, 95.0, lower_bound, upper_bound)
    print(f"✓ Resolution way outside (95): {score4:.2f}")
    assert score4 < score3, "Resolution further out should have worse score"

    print("\n✅ NUMERIC SCORING TESTS PASSED")
    return True


def test_multiple_choice_scoring():
    """Test multiple choice scoring."""
    print("\n" + "="*70)
    print("TESTING MULTIPLE CHOICE SCORING")
    print("="*70)

    # Create predictions for 4 options
    options = ["Option A", "Option B", "Option C", "Option D"]

    # Test case 1: Confident correct (predicted 0.7 on correct option)
    predictions1 = {"Option A": 0.7, "Option B": 0.15, "Option C": 0.10, "Option D": 0.05}
    score1 = multiple_choice_baseline_score(predictions1, "Option A")
    print(f"\n✓ Confident correct (p=0.7 on A): {score1:.2f}")
    assert score1 > 0, "Confident correct should have positive score"

    # Test case 2: Uniform distribution (random guess)
    predictions2 = {"Option A": 0.25, "Option B": 0.25, "Option C": 0.25, "Option D": 0.25}
    score2 = multiple_choice_baseline_score(predictions2, "Option A")
    print(f"✓ Uniform distribution (p=0.25 on each): {score2:.2f}")
    assert abs(score2) < 1, "Uniform prediction should have score near 0"

    # Test case 3: Wrong but some probability
    predictions3 = {"Option A": 0.1, "Option B": 0.6, "Option C": 0.2, "Option D": 0.1}
    score3 = multiple_choice_baseline_score(predictions3, "Option A")
    print(f"✓ Low probability on correct (p=0.1 on A): {score3:.2f}")
    assert score3 < 0, "Low probability on correct should have negative score"

    # Test case 4: Very confident and correct
    predictions4 = {"Option A": 0.85, "Option B": 0.05, "Option C": 0.05, "Option D": 0.05}
    score4 = multiple_choice_baseline_score(predictions4, "Option A")
    print(f"✓ Very confident correct (p=0.85 on A): {score4:.2f}")
    assert score4 > score1, "Higher confidence on correct should have better score"

    # Test case 5: Very low on correct (bad)
    predictions5 = {"Option A": 0.01, "Option B": 0.33, "Option C": 0.33, "Option D": 0.33}
    score5 = multiple_choice_baseline_score(predictions5, "Option A")
    print(f"✓ Very low on correct (p=0.01 on A): {score5:.2f}")
    assert score5 < score3, "Lower probability on correct should have worse score"

    print("\n✅ MULTIPLE CHOICE SCORING TESTS PASSED")
    return True


def test_with_real_questions():
    """Test scoring with real questions from local JSON."""
    print("\n" + "="*70)
    print("TESTING WITH REAL QUESTIONS")
    print("="*70)

    # Load questions from local JSON
    json_path = Path("data/test_questions_with_resolutions.json")
    if not json_path.exists():
        print(f"⚠️  Skipping real questions test - {json_path} not found")
        return True

    with open(json_path) as f:
        questions = json.load(f)

    print(f"\nLoaded {len(questions)} questions with resolutions\n")

    for q in questions:
        print(f"{'='*70}")
        print(f"Question: {q['question_text'][:60]}...")
        print(f"Type: {q['type']}")
        print(f"Resolution: {q['resolution']}")

        # Simulate a prediction and compute score
        if q['type'] == 'BinaryQuestion':
            # Simulate prediction: 70% for the correct outcome
            resolved_yes = q['resolution'].lower() == 'yes'
            prediction = 0.7 if resolved_yes else 0.3

            score = binary_baseline_score(prediction, resolved_yes)
            print(f"Simulated prediction: {prediction:.2f}")
            print(f"Score: {score:.2f}")
            assert score > 0, f"Expected positive score for correct-leaning prediction"

        elif q['type'] == 'NumericQuestion':
            # Simulate prediction centered on resolution
            resolution = float(q['resolution'])
            lower = q['lower_bound']
            upper = q['upper_bound']

            # Create percentiles centered on resolution ± 5%
            spread = (upper - lower) * 0.05
            percentiles = {
                "1": resolution - spread*3,
                "5": resolution - spread*2,
                "10": resolution - spread*1.5,
                "20": resolution - spread*1,
                "25": resolution - spread*0.8,
                "30": resolution - spread*0.6,
                "40": resolution - spread*0.4,
                "50": resolution,
                "60": resolution + spread*0.4,
                "70": resolution + spread*0.6,
                "75": resolution + spread*0.8,
                "80": resolution + spread*1,
                "90": resolution + spread*1.5,
                "95": resolution + spread*2,
                "99": resolution + spread*3,
            }

            score = numeric_baseline_score(percentiles, resolution, lower, upper)
            print(f"Simulated prediction: median={resolution:.2f}")
            print(f"Score: {score:.2f}")
            assert score > 0, f"Expected positive score for centered prediction"

        elif q['type'] == 'MultipleChoiceQuestion':
            # Simulate prediction: 60% on correct option, rest uniform
            options = q['options']
            resolution = q['resolution']

            num_options = len(options)
            remaining_prob = 0.4 / (num_options - 1)
            predictions = {opt: (0.6 if opt == resolution else remaining_prob) for opt in options}

            score = multiple_choice_baseline_score(predictions, resolution)
            print(f"Simulated prediction: {resolution}={predictions[resolution]:.2f}")
            print(f"Score: {score:.2f}")
            assert score > 0, f"Expected positive score for correct-leaning prediction"

        print()

    print("✅ REAL QUESTIONS SCORING TESTS PASSED")
    return True


def main():
    """Run all scoring tests."""
    print("="*70)
    print("COMPREHENSIVE SCORING TEST SUITE")
    print("="*70)
    print("\nTesting Metaculus-like log scoring for all question types")

    try:
        # Run unit tests
        test_binary_scoring()
        test_numeric_scoring()
        test_multiple_choice_scoring()

        # Run real questions test
        test_with_real_questions()

        # Summary
        print("\n" + "="*70)
        print("✅ ALL SCORING TESTS PASSED!")
        print("="*70)
        print("\nValidated scoring for:")
        print("  ✅ Binary questions (yes/no resolutions)")
        print("  ✅ Numeric questions (continuous values)")
        print("  ✅ Multiple choice questions (option names)")
        print("  ✅ Real questions from Metaculus")
        print()

        return 0

    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
