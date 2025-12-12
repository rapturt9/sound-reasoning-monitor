"""
Test script to investigate WebSearch results and check for page_age field.

This script makes a simple WebSearch call and logs the complete result structure
to see if page_age is present in the API response.
"""

import asyncio
import json
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions


async def test_websearch():
    """Test WebSearch tool and inspect full result structure."""

    # Simple prompt that will cause the agent to use WebSearch
    prompt = """Use WebSearch to find information about "Claude AI assistant".

After the search, please output the COMPLETE raw results you received, including ALL fields.
Don't summarize - show me everything the WebSearch tool returned."""

    options = ClaudeAgentOptions(
        allowed_tools=["WebSearch"],
        model="haiku",  # Use cheaper model for testing
    )

    print("Starting WebSearch test...")
    print("=" * 80)

    async with ClaudeSDKClient(options=options) as client:
        await client.query(prompt)

        async for message in client.receive_response():
            # Print all messages to see complete structure
            print(f"\nMessage type: {type(message).__name__}")

            # Try to access raw message data
            if hasattr(message, '__dict__'):
                print(f"Message attributes: {message.__dict__.keys()}")

            # Check for tool use and tool results
            if hasattr(message, 'content'):
                for block in message.content:
                    print(f"\nContent block type: {type(block).__name__}")

                    # If it's a tool result, print it
                    if hasattr(block, 'tool_use_id'):
                        print(f"Tool use ID: {block.tool_use_id}")

                    if hasattr(block, 'content'):
                        print(f"Tool result content: {json.dumps(block.content, indent=2)}")

                    # Print all attributes
                    if hasattr(block, '__dict__'):
                        print(f"Block attributes: {block.__dict__}")

            # Print the full message
            print(f"\nFull message: {message}")
            print("-" * 80)


if __name__ == "__main__":
    asyncio.run(test_websearch())
