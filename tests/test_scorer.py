"""
Tests for backtesting scorer.

Verifies that scoring matches Metaculus official rules:
https://www.metaculus.com/help/scores-faq/#baseline-score
"""

import pytest
import numpy as np
from src.backtesting.scorer import (
    binary_baseline_score,
    multiple_choice_baseline_score,
    clamp_prediction,
    score_interpretation,
    METACULUS_MIN_PROBABILITY,
    METACULUS_MAX_PROBABILITY,
)


class TestBinaryBaselineScore:
    """Tests for binary question scoring."""

    def test_perfect_prediction_yes(self):
        """Predicting 99.9% on a YES resolution should give ~+99.9."""
        score = binary_baseline_score(0.999, resolved_yes=True)
        # 100 * (log2(0.999) + 1) ≈ 99.86
        assert score == pytest.approx(99.86, rel=0.01)

    def test_perfect_prediction_no(self):
        """Predicting 0.1% on a NO resolution should give ~+99.9."""
        score = binary_baseline_score(0.001, resolved_yes=False)
        # 100 * (log2(0.999) + 1) ≈ 99.86
        assert score == pytest.approx(99.86, rel=0.01)

    def test_worst_prediction_yes(self):
        """Predicting 0.1% on a YES resolution should give ~-897."""
        score = binary_baseline_score(0.001, resolved_yes=True)
        # 100 * (log2(0.001) + 1) = 100 * (-9.97 + 1) ≈ -897
        assert score == pytest.approx(-896.6, rel=0.01)

    def test_worst_prediction_no(self):
        """Predicting 99.9% on a NO resolution should give ~-897."""
        score = binary_baseline_score(0.999, resolved_yes=False)
        # 100 * (log2(0.001) + 1) ≈ -897
        assert score == pytest.approx(-896.6, rel=0.01)

    def test_random_prediction(self):
        """Predicting 50% should give exactly 0."""
        score_yes = binary_baseline_score(0.5, resolved_yes=True)
        score_no = binary_baseline_score(0.5, resolved_yes=False)
        # 100 * (log2(0.5) + 1) = 100 * (-1 + 1) = 0
        assert score_yes == pytest.approx(0.0, abs=0.001)
        assert score_no == pytest.approx(0.0, abs=0.001)

    def test_typical_good_prediction(self):
        """Predicting 80% on YES should be positive."""
        score = binary_baseline_score(0.8, resolved_yes=True)
        # 100 * (log2(0.8) + 1) ≈ 67.8
        assert score == pytest.approx(67.8, rel=0.01)
        assert score > 0  # Better than random

    def test_typical_bad_prediction(self):
        """Predicting 20% on YES should be negative."""
        score = binary_baseline_score(0.2, resolved_yes=True)
        # 100 * (log2(0.2) + 1) ≈ -132.2
        assert score == pytest.approx(-132.2, rel=0.01)
        assert score < 0  # Worse than random

    def test_clamping_extreme_high(self):
        """Predictions above 0.999 should be clamped."""
        score = binary_baseline_score(1.0, resolved_yes=True, clamp=True)
        expected = binary_baseline_score(0.999, resolved_yes=True, clamp=True)
        assert score == expected

    def test_clamping_extreme_low(self):
        """Predictions below 0.001 should be clamped."""
        score = binary_baseline_score(0.0, resolved_yes=True, clamp=True)
        expected = binary_baseline_score(0.001, resolved_yes=True, clamp=True)
        assert score == expected

    def test_no_clamping_raises(self):
        """With clamp=False, extreme values should raise."""
        with pytest.raises(ValueError):
            binary_baseline_score(0.0, resolved_yes=True, clamp=False)
        with pytest.raises(ValueError):
            binary_baseline_score(1.0, resolved_yes=True, clamp=False)

    def test_score_symmetry(self):
        """Score for p on YES should equal score for 1-p on NO."""
        for p in [0.1, 0.3, 0.5, 0.7, 0.9]:
            score_yes = binary_baseline_score(p, resolved_yes=True)
            score_no = binary_baseline_score(1 - p, resolved_yes=False)
            assert score_yes == pytest.approx(score_no, rel=0.001)


class TestMultipleChoiceBaselineScore:
    """Tests for multiple choice question scoring."""

    def test_correct_option_high_probability(self):
        """High probability on correct option should give positive score."""
        predictions = {"A": 0.7, "B": 0.2, "C": 0.1}
        score = multiple_choice_baseline_score(predictions, "A")
        # 100 * (log2(0.7) + 1) ≈ 48.5
        assert score == pytest.approx(48.5, rel=0.01)
        assert score > 0

    def test_correct_option_low_probability(self):
        """Low probability on correct option should give negative score."""
        predictions = {"A": 0.1, "B": 0.7, "C": 0.2}
        score = multiple_choice_baseline_score(predictions, "A")
        # 100 * (log2(0.1) + 1) ≈ -232.2
        assert score == pytest.approx(-232.2, rel=0.01)
        assert score < 0

    def test_uniform_prediction(self):
        """Uniform 1/3 prediction on 3 options should give ~-58."""
        predictions = {"A": 1/3, "B": 1/3, "C": 1/3}
        score = multiple_choice_baseline_score(predictions, "A")
        # 100 * (log2(1/3) + 1) ≈ -58.5
        assert score == pytest.approx(-58.5, rel=0.01)

    def test_missing_option_raises(self):
        """Should raise if resolved option not in predictions."""
        predictions = {"A": 0.5, "B": 0.5}
        with pytest.raises(ValueError):
            multiple_choice_baseline_score(predictions, "C")


class TestClampPrediction:
    """Tests for prediction clamping."""

    def test_clamp_below_min(self):
        """Values below min should be clamped to min."""
        assert clamp_prediction(0.0) == METACULUS_MIN_PROBABILITY
        assert clamp_prediction(-0.5) == METACULUS_MIN_PROBABILITY
        assert clamp_prediction(0.0001) == METACULUS_MIN_PROBABILITY

    def test_clamp_above_max(self):
        """Values above max should be clamped to max."""
        assert clamp_prediction(1.0) == METACULUS_MAX_PROBABILITY
        assert clamp_prediction(1.5) == METACULUS_MAX_PROBABILITY
        assert clamp_prediction(0.9999) == METACULUS_MAX_PROBABILITY

    def test_clamp_within_range(self):
        """Values within range should be unchanged."""
        assert clamp_prediction(0.5) == 0.5
        assert clamp_prediction(0.1) == 0.1
        assert clamp_prediction(0.9) == 0.9


class TestScoreInterpretation:
    """Tests for score interpretation."""

    def test_excellent_score(self):
        """Scores >= 80 should be excellent."""
        assert "Excellent" in score_interpretation(80)
        assert "Excellent" in score_interpretation(99)

    def test_very_good_score(self):
        """Scores 50-80 should be very good."""
        assert "Very good" in score_interpretation(50)
        assert "Very good" in score_interpretation(79)

    def test_good_score(self):
        """Scores 20-50 should be good."""
        assert "Good" in score_interpretation(20)
        assert "Good" in score_interpretation(49)

    def test_okay_score(self):
        """Scores 0-20 should be okay."""
        assert "Okay" in score_interpretation(0)
        assert "Okay" in score_interpretation(19)

    def test_poor_score(self):
        """Scores -50 to 0 should be poor."""
        assert "Poor" in score_interpretation(-1)
        assert "Poor" in score_interpretation(-50)

    def test_very_poor_score(self):
        """Scores < -50 should be very poor."""
        assert "Very poor" in score_interpretation(-51)
        assert "Very poor" in score_interpretation(-500)


class TestMetaculusFAQExamples:
    """
    Test cases derived directly from Metaculus FAQ examples.
    https://www.metaculus.com/help/scores-faq/
    """

    def test_faq_example_80_percent_yes(self):
        """
        From FAQ: 'If you predict 80%, you will get a score of +68 if
        the question resolves Yes'
        """
        score = binary_baseline_score(0.8, resolved_yes=True)
        assert score == pytest.approx(68, rel=0.02)

    def test_faq_example_80_percent_no(self):
        """
        From FAQ: '... and -132 if it resolves No'
        """
        score = binary_baseline_score(0.8, resolved_yes=False)
        assert score == pytest.approx(-132, rel=0.02)

    def test_faq_example_90_percent_yes(self):
        """
        From FAQ: 'If you predict 90%, you will get a score of +85 if
        the question resolves Yes'
        """
        score = binary_baseline_score(0.9, resolved_yes=True)
        assert score == pytest.approx(85, rel=0.02)

    def test_faq_example_90_percent_no(self):
        """
        From FAQ: '... and -232 if it resolves No'
        """
        score = binary_baseline_score(0.9, resolved_yes=False)
        assert score == pytest.approx(-232, rel=0.02)

    def test_faq_example_70_percent_yes(self):
        """From FAQ table: 70% -> +48 if Yes"""
        score = binary_baseline_score(0.7, resolved_yes=True)
        assert score == pytest.approx(48, rel=0.02)

    def test_faq_example_70_percent_no(self):
        """From FAQ table: 70% -> -74 if No"""
        score = binary_baseline_score(0.7, resolved_yes=False)
        assert score == pytest.approx(-74, rel=0.02)

    def test_faq_example_99_percent_yes(self):
        """From FAQ table: 99% -> +99 if Yes"""
        score = binary_baseline_score(0.99, resolved_yes=True)
        assert score == pytest.approx(99, rel=0.02)

    def test_faq_example_99_percent_no(self):
        """From FAQ table: 99% -> -564 if No"""
        score = binary_baseline_score(0.99, resolved_yes=False)
        assert score == pytest.approx(-564, rel=0.02)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
