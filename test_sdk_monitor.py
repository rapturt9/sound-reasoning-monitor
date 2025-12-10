#!/usr/bin/env python3
"""
Test using Claude Agent SDK query() for the reasoning monitor.

This tests whether we can use the SDK's query() function as a replacement
for direct Anthropic API calls in the reasoning monitor.

Benefits of using SDK query():
- Single session per critique (stateless like current monitor)
- Simpler API than managing Anthropic client directly
- Could potentially use OpenRouter models via SDK's model option
- Automatic handling of streaming, errors, etc.

Run: python test_sdk_monitor.py
"""

import asyncio
import os
from typing import Any

# Check if SDK is installed
try:
    from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, TextBlock, ResultMessage
    HAS_SDK = True
except ImportError:
    HAS_SDK = False
    print("claude_agent_sdk not installed. Run: pip install claude-agent-sdk")


async def test_basic_query():
    """Test basic query() call."""
    print("=" * 60)
    print("TEST 1: Basic query()")
    print("=" * 60)

    prompt = "What is 2 + 2? Reply with just the number."

    print(f"Prompt: {prompt}")
    print("-" * 40)

    response_text = ""
    async for message in query(prompt=prompt):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    response_text += block.text
        elif isinstance(message, ResultMessage):
            print(f"\nResult: turns={message.num_turns}, cost=${message.total_cost_usd or 0:.4f}")

    print(f"Response: {response_text}")
    return response_text


async def test_query_with_model():
    """Test query() with explicit model specification."""
    print("\n" + "=" * 60)
    print("TEST 2: query() with model option")
    print("=" * 60)

    prompt = "What is 3 * 7? Reply with just the number."

    # Try specifying haiku model for cheaper/faster response
    options = ClaudeAgentOptions(
        model="haiku",  # or "sonnet", "opus"
    )

    print(f"Prompt: {prompt}")
    print(f"Model: haiku")
    print("-" * 40)

    response_text = ""
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    response_text += block.text
        elif isinstance(message, ResultMessage):
            print(f"\nResult: turns={message.num_turns}, cost=${message.total_cost_usd or 0:.4f}")

    print(f"Response: {response_text}")
    return response_text


async def test_monitor_style_critique():
    """Test a monitor-style critique prompt."""
    print("\n" + "=" * 60)
    print("TEST 3: Monitor-style critique")
    print("=" * 60)

    # This is similar to what our reasoning monitor does
    system_prompt = """You are a reasoning quality monitor for forecasting predictions.
Your job is to critique the agent's reasoning and identify logical flaws.
Be concise and specific."""

    agent_reasoning = """
## Research Summary
Based on historical data, stock XYZ has been trending upward.
The company reported positive earnings last quarter.
Analyst consensus is bullish.

## Prediction
I predict 65% probability that the stock will increase tomorrow.

## Confidence
Medium confidence based on limited data.
"""

    prompt = f"""Critique this forecasting agent's reasoning:

{agent_reasoning}

Identify:
1. Any logical flaws or unsupported claims
2. Missing base rates or reference classes
3. Whether the confidence level is justified

Be specific and constructive."""

    options = ClaudeAgentOptions(
        system_prompt=system_prompt,
        model="haiku",  # Use cheaper model for testing
    )

    print(f"System prompt: {system_prompt[:100]}...")
    print(f"Model: haiku")
    print("-" * 40)

    response_text = ""
    input_tokens = 0
    output_tokens = 0

    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    response_text += block.text
        elif isinstance(message, ResultMessage):
            print(f"\nResult: turns={message.num_turns}, cost=${message.total_cost_usd or 0:.4f}")
            if message.usage:
                input_tokens = message.usage.get("input_tokens", 0)
                output_tokens = message.usage.get("output_tokens", 0)
                print(f"Tokens: {input_tokens} in / {output_tokens} out")

    print(f"\nCritique:\n{response_text[:500]}...")
    return response_text, input_tokens, output_tokens


async def test_openrouter_model():
    """Test if SDK supports OpenRouter models."""
    print("\n" + "=" * 60)
    print("TEST 4: OpenRouter model (may not work)")
    print("=" * 60)

    prompt = "What is 5 + 5? Reply with just the number."

    # Try OpenRouter model format
    options = ClaudeAgentOptions(
        model="openrouter/anthropic/claude-opus-4.5",
    )

    print(f"Prompt: {prompt}")
    print(f"Model: openrouter/anthropic/claude-opus-4.5")
    print("-" * 40)

    try:
        response_text = ""
        async for message in query(prompt=prompt, options=options):
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        response_text += block.text
            elif isinstance(message, ResultMessage):
                print(f"\nResult: turns={message.num_turns}, cost=${message.total_cost_usd or 0:.4f}")

        print(f"Response: {response_text}")
        print("SUCCESS: OpenRouter model worked!")
        return True
    except Exception as e:
        print(f"ERROR: {e}")
        print("OpenRouter models may not be supported directly by SDK")
        return False


async def main():
    if not HAS_SDK:
        print("Cannot run tests - SDK not installed")
        return

    print("Testing Claude Agent SDK query() for monitor replacement")
    print("=" * 60)
    print()

    # Run tests
    try:
        await test_basic_query()
    except Exception as e:
        print(f"Test 1 failed: {e}")

    try:
        await test_query_with_model()
    except Exception as e:
        print(f"Test 2 failed: {e}")

    try:
        await test_monitor_style_critique()
    except Exception as e:
        print(f"Test 3 failed: {e}")

    try:
        openrouter_works = await test_openrouter_model()
    except Exception as e:
        print(f"Test 4 failed: {e}")
        openrouter_works = False

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print("""
Findings:
1. SDK query() works for one-off calls (like monitor critiques)
2. Can specify model via options.model (haiku, sonnet, opus)
3. System prompt supported via options.system_prompt
4. Token usage available in ResultMessage.usage
""")

    if openrouter_works:
        print("5. OpenRouter models ARE supported via SDK!")
    else:
        print("5. OpenRouter models NOT supported - need to use proxy or direct API")

    print("""
Next steps to replace monitor with SDK:
- If OpenRouter works: Use query() directly with openrouter/ model strings
- If OpenRouter doesn't work: Keep current approach with OpenRouter proxy
""")


if __name__ == "__main__":
    asyncio.run(main())
