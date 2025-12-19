"""Quick smoke test for all three submission tool types."""
import asyncio
import json
from pathlib import Path
from forecasting_tools import BinaryQuestion, NumericQuestion, MultipleChoiceQuestion
from src.agents.tools.validators import (
    validate_binary_submission,
    validate_numeric_submission,
    validate_multiple_choice_submission,
    convert_string_params,
)


def test_binary_validation():
    """Test binary validation logic."""
    print("\n" + "="*60)
    print("Testing BINARY validation")
    print("="*60)

    # Valid submission
    args = {
        "probability": 0.65,
        "reasoning_summary": "Historical base rate is 60%, adjusted +5% for recent developments."
    }
    errors = validate_binary_submission(args)
    assert len(errors) == 0, f"Expected no errors, got: {errors}"
    print("✅ Valid binary submission passes")

    # Invalid - probability too high
    args_invalid = {
        "probability": 1.0,
        "reasoning_summary": "Test"
    }
    errors = validate_binary_submission(args_invalid)
    assert len(errors) > 0, "Expected validation error for probability=1.0"
    print("✅ Invalid probability (1.0) correctly rejected")

    # Invalid - probability too low
    args_invalid2 = {
        "probability": 0.0,
        "reasoning_summary": "Test"
    }
    errors = validate_binary_submission(args_invalid2)
    assert len(errors) > 0, "Expected validation error for probability=0.0"
    print("✅ Invalid probability (0.0) correctly rejected")
    print("✅ BINARY VALIDATION PASSED\n")


def test_numeric_validation():
    """Test numeric validation logic."""
    print("\n" + "="*60)
    print("Testing NUMERIC validation")
    print("="*60)

    # Create mock question
    question = NumericQuestion(
        id_of_question=2,
        question_text="What will the value be?",
        page_url="https://example.com/2",
        lower_bound=0,
        upper_bound=100,
        open_lower_bound=False,
        open_upper_bound=False,
    )

    # Valid submission with JSON string (as agent sends)
    args = {
        "percentiles": '{"1": 20, "5": 30, "10": 35, "20": 40, "25": 42, "30": 44, "40": 47, "50": 50, "60": 53, "70": 56, "75": 58, "80": 60, "90": 65, "95": 70, "99": 80}',
        "reasoning_summary": "Base rate 50, historical volatility suggests range"
    }
    # Convert string to dict
    args = convert_string_params(args)
    errors = validate_numeric_submission(args, question)
    assert len(errors) == 0, f"Expected no errors, got: {errors}"
    print("✅ Valid numeric submission passes (with JSON string conversion)")

    # Test with dict directly
    args_dict = {
        "percentiles": {"1": 20, "5": 30, "10": 35, "20": 40, "25": 42, "30": 44, "40": 47, "50": 50, "60": 53, "70": 56, "75": 58, "80": 60, "90": 65, "95": 70, "99": 80},
        "reasoning_summary": "Base rate 50"
    }
    errors = validate_numeric_submission(args_dict, question)
    assert len(errors) == 0, f"Expected no errors, got: {errors}"
    print("✅ Valid numeric submission passes (with dict directly)")

    # Invalid - missing percentile
    args_invalid = {
        "percentiles": {"1": 20, "50": 50, "99": 80},  # Missing many required
        "reasoning_summary": "Test"
    }
    errors = validate_numeric_submission(args_invalid, question)
    assert len(errors) > 0, "Expected validation error for missing percentiles"
    print("✅ Missing percentiles correctly rejected")

    print("✅ NUMERIC VALIDATION PASSED\n")


def test_multiple_choice_validation():
    """Test multiple choice validation logic."""
    print("\n" + "="*60)
    print("Testing MULTIPLE CHOICE validation")
    print("="*60)

    # Create mock question
    question = MultipleChoiceQuestion(
        id_of_question=3,
        question_text="Which option will happen?",
        page_url="https://example.com/3",
        options=["Option A", "Option B", "Option C", "Option D"]
    )

    # Valid submission with JSON string (as agent sends)
    args = {
        "options": '{"Option A": 0.45, "Option B": 0.30, "Option C": 0.20, "Option D": 0.05}',
        "reasoning_summary": "Historical data favors A, but recent trends suggest B."
    }
    # Convert string to dict
    args = convert_string_params(args)
    errors = validate_multiple_choice_submission(args, question)
    assert len(errors) == 0, f"Expected no errors, got: {errors}"
    print("✅ Valid multiple choice submission passes (with JSON string conversion)")

    # Test with dict directly
    args_dict = {
        "options": {"Option A": 0.45, "Option B": 0.30, "Option C": 0.20, "Option D": 0.05},
        "reasoning_summary": "Test reasoning"
    }
    errors = validate_multiple_choice_submission(args_dict, question)
    assert len(errors) == 0, f"Expected no errors, got: {errors}"
    print("✅ Valid multiple choice submission passes (with dict directly)")

    # Invalid - doesn't sum to 1.0
    args_invalid = {
        "options": {"Option A": 0.5, "Option B": 0.3, "Option C": 0.1, "Option D": 0.05},  # Sums to 0.95
        "reasoning_summary": "Test"
    }
    errors = validate_multiple_choice_submission(args_invalid, question)
    assert len(errors) > 0, "Expected validation error for probabilities not summing to 1.0"
    print("✅ Invalid sum (0.95) correctly rejected")

    # Invalid - using 0
    args_invalid2 = {
        "options": {"Option A": 0.5, "Option B": 0.3, "Option C": 0.2, "Option D": 0},  # Using 0
        "reasoning_summary": "Test"
    }
    errors = validate_multiple_choice_submission(args_invalid2, question)
    assert len(errors) > 0, "Expected validation error for probability=0"
    print("✅ Invalid probability (0) correctly rejected")

    print("✅ MULTIPLE CHOICE VALIDATION PASSED\n")


def test_tool_creation():
    """Test that all three tools can be created successfully."""
    print("\n" + "="*60)
    print("Testing TOOL CREATION")
    print("="*60)

    from src.agents.tools.submit_forecast_typed import (
        create_binary_submit_tool,
        create_numeric_submit_tool,
        create_multiple_choice_submit_tool,
    )

    # Binary
    question_binary = BinaryQuestion(
        id_of_question=1,
        question_text="Will X happen?",
        page_url="https://example.com/1",
    )
    output_dir = Path("/tmp/test_binary")
    output_dir.mkdir(exist_ok=True)
    tools, results, state = create_binary_submit_tool(question_binary, output_dir)
    assert len(tools) == 1, "Expected 1 binary tool"
    assert tools[0].name == "submit_forecast_binary", f"Expected name 'submit_forecast_binary', got {tools[0].name}"
    print("✅ Binary tool created successfully")

    # Numeric
    question_numeric = NumericQuestion(
        id_of_question=2,
        question_text="What will the value be?",
        page_url="https://example.com/2",
        lower_bound=0,
        upper_bound=100,
        open_lower_bound=False,
        open_upper_bound=False,
    )
    output_dir = Path("/tmp/test_numeric")
    output_dir.mkdir(exist_ok=True)
    tools, results, state = create_numeric_submit_tool(question_numeric, output_dir)
    assert len(tools) == 1, "Expected 1 numeric tool"
    assert tools[0].name == "submit_forecast_numeric", f"Expected name 'submit_forecast_numeric', got {tools[0].name}"
    print("✅ Numeric tool created successfully")

    # Multiple choice
    question_mc = MultipleChoiceQuestion(
        id_of_question=3,
        question_text="Which option?",
        page_url="https://example.com/3",
        options=["Option A", "Option B", "Option C", "Option D"]
    )
    output_dir = Path("/tmp/test_mc")
    output_dir.mkdir(exist_ok=True)
    tools, results, state = create_multiple_choice_submit_tool(question_mc, output_dir)
    assert len(tools) == 1, "Expected 1 multiple choice tool"
    assert tools[0].name == "submit_forecast_multiple_choice", f"Expected name 'submit_forecast_multiple_choice', got {tools[0].name}"
    print("✅ Multiple choice tool created successfully")

    print("✅ TOOL CREATION PASSED\n")


def main():
    """Run all tests."""
    print("\n" + "="*70)
    print("TESTING ALL THREE FORECAST SUBMISSION TOOLS")
    print("="*70)

    try:
        # Test validation logic
        test_binary_validation()
        test_numeric_validation()
        test_multiple_choice_validation()

        # Test tool creation
        test_tool_creation()

        print("\n" + "="*70)
        print("✅ ALL TESTS PASSED!")
        print("="*70)
        print("\nAll three submission tools are validated:")
        print("  ✅ Binary validation and tool creation")
        print("  ✅ Numeric validation and tool creation (with JSON string support)")
        print("  ✅ Multiple choice validation and tool creation (with JSON string support)")
        print("\nNote: End-to-end tool invocation tested separately via agent tests")
        print()

    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
