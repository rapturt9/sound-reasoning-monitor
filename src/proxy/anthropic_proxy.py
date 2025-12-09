"""
Anthropic-to-OpenRouter Proxy Server.

This module provides an embedded FastAPI server that translates Anthropic API
requests to OpenRouter/LiteLLM format, enabling use of any OpenRouter model
with ClaudeSDKClient.

Usage:
    from src.proxy import start_proxy_server, stop_proxy_server

    port = start_proxy_server(model="openrouter/openai/gpt-oss-120b")
    os.environ["ANTHROPIC_BASE_URL"] = f"http://127.0.0.1:{port}"

    # ... use ClaudeSDKClient ...

    stop_proxy_server()
"""

import asyncio
import json
import threading
import time
import uuid
from typing import Any, AsyncGenerator, Dict, List, Optional

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse

# Global state
_server_thread: Optional[threading.Thread] = None
_server_instance: Optional[uvicorn.Server] = None
_current_model: str = "openrouter/openai/gpt-oss-120b"

# Usage tracking
_total_input_tokens: int = 0
_total_output_tokens: int = 0
_total_cost: float = 0.0
_request_count: int = 0

# Create FastAPI app
app = FastAPI(title="Anthropic-to-OpenRouter Proxy")


def get_usage_stats() -> Dict[str, Any]:
    """Get accumulated usage statistics from the proxy."""
    return {
        "input_tokens": _total_input_tokens,
        "output_tokens": _total_output_tokens,
        "total_tokens": _total_input_tokens + _total_output_tokens,
        "cost": _total_cost,
        "request_count": _request_count,
        "model": _current_model,
    }


def reset_usage_stats():
    """Reset usage statistics."""
    global _total_input_tokens, _total_output_tokens, _total_cost, _request_count
    _total_input_tokens = 0
    _total_output_tokens = 0
    _total_cost = 0.0
    _request_count = 0


def _update_usage(input_tokens: int, output_tokens: int, cost: float = 0.0):
    """Update accumulated usage statistics."""
    global _total_input_tokens, _total_output_tokens, _total_cost, _request_count
    _total_input_tokens += input_tokens
    _total_output_tokens += output_tokens
    _total_cost += cost
    _request_count += 1


# =============================================================================
# Request Conversion: Anthropic → LiteLLM
# =============================================================================

def convert_anthropic_to_litellm(request: dict, model: str) -> dict:
    """
    Convert Anthropic API request to LiteLLM/OpenAI format.

    Args:
        request: Anthropic API request body
        model: LiteLLM model string (e.g., "openrouter/openai/gpt-oss-120b")

    Returns:
        LiteLLM-compatible request dict
    """
    messages = []

    # Handle system message
    system = request.get("system")
    if system:
        if isinstance(system, str):
            messages.append({"role": "system", "content": system})
        elif isinstance(system, list):
            # Anthropic system can be content blocks
            text_parts = []
            for block in system:
                if isinstance(block, dict) and block.get("type") == "text":
                    text_parts.append(block.get("text", ""))
                elif isinstance(block, str):
                    text_parts.append(block)
            messages.append({"role": "system", "content": "\n".join(text_parts)})

    # Convert messages
    for msg in request.get("messages", []):
        role = msg.get("role")
        content = msg.get("content")

        if role == "user":
            converted = convert_user_message(content)
            messages.extend(converted)
        elif role == "assistant":
            converted = convert_assistant_message(content)
            if converted:
                messages.append(converted)

    # Build LiteLLM request
    litellm_request = {
        "model": model,
        "messages": messages,
        "stream": request.get("stream", False),
    }

    # Copy optional parameters
    if "max_tokens" in request:
        litellm_request["max_tokens"] = min(request["max_tokens"], 16384)
    if "temperature" in request:
        litellm_request["temperature"] = request["temperature"]
    if "top_p" in request:
        litellm_request["top_p"] = request["top_p"]
    if "stop_sequences" in request:
        litellm_request["stop"] = request["stop_sequences"]

    # Convert tools
    tools = request.get("tools")
    if tools:
        litellm_request["tools"] = convert_tools(tools)

    return litellm_request


def convert_user_message(content: Any) -> List[dict]:
    """Convert Anthropic user message content to OpenAI format."""
    messages = []

    if isinstance(content, str):
        messages.append({"role": "user", "content": content})
    elif isinstance(content, list):
        text_parts = []
        tool_results = []

        for block in content:
            if isinstance(block, dict):
                block_type = block.get("type")

                if block_type == "text":
                    text_parts.append(block.get("text", ""))

                elif block_type == "tool_result":
                    # Tool results need special handling
                    tool_use_id = block.get("tool_use_id", "")
                    result_content = block.get("content", "")

                    # Content can be string or list of blocks
                    if isinstance(result_content, list):
                        result_text = ""
                        for rc in result_content:
                            if isinstance(rc, dict) and rc.get("type") == "text":
                                result_text += rc.get("text", "")
                            elif isinstance(rc, str):
                                result_text += rc
                        result_content = result_text

                    tool_results.append({
                        "role": "tool",
                        "tool_call_id": tool_use_id,
                        "content": str(result_content),
                    })

                elif block_type == "image":
                    # Handle image content (base64 or URL)
                    source = block.get("source", {})
                    if source.get("type") == "base64":
                        media_type = source.get("media_type", "image/png")
                        data = source.get("data", "")
                        text_parts.append(f"[Image: {media_type}]")
                    elif source.get("type") == "url":
                        text_parts.append(f"[Image URL: {source.get('url', '')}]")

        # Add text message if any
        if text_parts:
            messages.append({"role": "user", "content": "\n".join(text_parts)})

        # Add tool results
        messages.extend(tool_results)

    return messages if messages else [{"role": "user", "content": ""}]


def convert_assistant_message(content: Any) -> Optional[dict]:
    """Convert Anthropic assistant message content to OpenAI format."""
    if isinstance(content, str):
        return {"role": "assistant", "content": content}

    if isinstance(content, list):
        text_parts = []
        tool_calls = []

        for block in content:
            if isinstance(block, dict):
                block_type = block.get("type")

                if block_type == "text":
                    text_parts.append(block.get("text", ""))

                elif block_type == "tool_use":
                    tool_calls.append({
                        "id": block.get("id", str(uuid.uuid4())),
                        "type": "function",
                        "function": {
                            "name": block.get("name", ""),
                            "arguments": json.dumps(block.get("input", {})),
                        }
                    })

        msg = {"role": "assistant"}
        if text_parts:
            msg["content"] = "\n".join(text_parts)
        if tool_calls:
            msg["tool_calls"] = tool_calls
            if "content" not in msg:
                msg["content"] = None

        return msg if (text_parts or tool_calls) else None

    return None


def convert_tools(tools: List[dict]) -> List[dict]:
    """Convert Anthropic tool definitions to OpenAI function format."""
    converted = []
    for tool in tools:
        input_schema = tool.get("input_schema", {})

        # Ensure required fields are set in the schema
        # If schema has 'properties', extract required fields
        if "properties" in input_schema and "required" not in input_schema:
            # Find properties that look required (based on tool name patterns)
            props = input_schema.get("properties", {})
            required = []
            for prop_name in props:
                # Mark 'query' as always required for search tools
                if prop_name == "query":
                    required.append(prop_name)
            if required:
                input_schema = {**input_schema, "required": required}

        converted.append({
            "type": "function",
            "function": {
                "name": tool.get("name", ""),
                "description": tool.get("description", ""),
                "parameters": input_schema,
            }
        })
    return converted


# =============================================================================
# Response Conversion: LiteLLM → Anthropic
# =============================================================================

def convert_litellm_to_anthropic(response: dict) -> dict:
    """
    Convert LiteLLM/OpenAI response to Anthropic format.

    Args:
        response: LiteLLM response dict

    Returns:
        Anthropic-formatted response dict
    """
    choice = response.get("choices", [{}])[0]
    message = choice.get("message", {})
    finish_reason = choice.get("finish_reason", "stop")

    # Build content blocks
    content = []

    # Add text content (check both content and reasoning_content for reasoning models)
    text = message.get("content")
    reasoning_content = message.get("reasoning_content")

    # Some models put response in reasoning_content (like gpt-oss-120b)
    if reasoning_content and not text:
        text = reasoning_content

    if text:
        content.append({"type": "text", "text": text})

    # Add tool use blocks
    tool_calls = message.get("tool_calls") or []
    for tc in tool_calls:
        func = tc.get("function", {})
        try:
            args = json.loads(func.get("arguments", "{}"))
        except json.JSONDecodeError:
            args = {}

        content.append({
            "type": "tool_use",
            "id": tc.get("id", str(uuid.uuid4())),
            "name": func.get("name", ""),
            "input": args,
        })

    # Map finish reason
    stop_reason_map = {
        "stop": "end_turn",
        "length": "max_tokens",
        "tool_calls": "tool_use",
        "function_call": "tool_use",
    }
    stop_reason = stop_reason_map.get(finish_reason, "end_turn")

    # Build usage
    usage = response.get("usage", {})
    anthropic_usage = {
        "input_tokens": usage.get("prompt_tokens", 0),
        "output_tokens": usage.get("completion_tokens", 0),
    }

    return {
        "id": response.get("id", f"msg_{uuid.uuid4().hex[:24]}"),
        "type": "message",
        "role": "assistant",
        "content": content,
        "model": response.get("model", _current_model),
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": anthropic_usage,
    }


# =============================================================================
# Streaming Handler
# =============================================================================

async def handle_streaming_with_usage(response_stream) -> AsyncGenerator[tuple[str, Optional[Dict[str, int]]], None]:
    """
    Convert LiteLLM streaming response to Anthropic SSE format.

    Yields tuples of (sse_chunk, usage_info) where usage_info is populated at the end.

    Anthropic-style SSE events:
    - message_start
    - content_block_start
    - content_block_delta
    - content_block_stop
    - message_delta
    - message_stop
    """
    message_id = f"msg_{uuid.uuid4().hex[:24]}"

    # Emit message_start
    yield f"event: message_start\ndata: {json.dumps({'type': 'message_start', 'message': {'id': message_id, 'type': 'message', 'role': 'assistant', 'content': [], 'model': _current_model, 'stop_reason': None, 'stop_sequence': None, 'usage': {'input_tokens': 0, 'output_tokens': 0}}})}\n\n", None

    content_block_index = 0
    current_block_type = None
    accumulated_text = ""
    tool_calls = {}  # id -> {name, arguments}

    input_tokens = 0
    output_tokens = 0

    async for chunk in response_stream:
        if hasattr(chunk, "dict"):
            chunk = chunk.dict()
        elif hasattr(chunk, "model_dump"):
            chunk = chunk.model_dump()

        # Track usage if available
        if "usage" in chunk:
            input_tokens = chunk["usage"].get("prompt_tokens", input_tokens)
            output_tokens = chunk["usage"].get("completion_tokens", output_tokens)

        choices = chunk.get("choices", [])
        if not choices:
            continue

        delta = choices[0].get("delta", {})
        finish_reason = choices[0].get("finish_reason")

        # Handle text content
        if "content" in delta and delta["content"]:
            if current_block_type != "text":
                # Start new text block
                if current_block_type is not None:
                    # Close previous block
                    yield f"event: content_block_stop\ndata: {json.dumps({'type': 'content_block_stop', 'index': content_block_index - 1})}\n\n", None

                yield f"event: content_block_start\ndata: {json.dumps({'type': 'content_block_start', 'index': content_block_index, 'content_block': {'type': 'text', 'text': ''}})}\n\n", None
                current_block_type = "text"
                content_block_index += 1

            text_delta = delta["content"]
            accumulated_text += text_delta
            yield f"event: content_block_delta\ndata: {json.dumps({'type': 'content_block_delta', 'index': content_block_index - 1, 'delta': {'type': 'text_delta', 'text': text_delta}})}\n\n", None

        # Handle tool calls
        if "tool_calls" in delta and delta["tool_calls"]:
            for tc in delta["tool_calls"]:
                tc_index = tc.get("index", 0)
                tc_id = tc.get("id")
                func = tc.get("function", {})

                if tc_id:
                    # New tool call starting
                    if current_block_type == "text":
                        # Close text block
                        yield f"event: content_block_stop\ndata: {json.dumps({'type': 'content_block_stop', 'index': content_block_index - 1})}\n\n", None

                    tool_calls[tc_id] = {"name": func.get("name", ""), "arguments": ""}

                    yield f"event: content_block_start\ndata: {json.dumps({'type': 'content_block_start', 'index': content_block_index, 'content_block': {'type': 'tool_use', 'id': tc_id, 'name': func.get('name', ''), 'input': {}}})}\n\n", None
                    current_block_type = "tool_use"
                    content_block_index += 1

                # Accumulate arguments
                if "arguments" in func:
                    # Find the tool call to update
                    for tid, tdata in tool_calls.items():
                        if tdata["name"] == func.get("name", tdata["name"]) or tc_id == tid:
                            tdata["arguments"] += func["arguments"]
                            # Emit partial JSON delta
                            yield f"event: content_block_delta\ndata: {json.dumps({'type': 'content_block_delta', 'index': content_block_index - 1, 'delta': {'type': 'input_json_delta', 'partial_json': func['arguments']}})}\n\n", None
                            break

        # Handle finish
        if finish_reason:
            # Close current block
            if current_block_type is not None:
                yield f"event: content_block_stop\ndata: {json.dumps({'type': 'content_block_stop', 'index': content_block_index - 1})}\n\n", None

            # Map finish reason
            stop_reason_map = {
                "stop": "end_turn",
                "length": "max_tokens",
                "tool_calls": "tool_use",
            }
            stop_reason = stop_reason_map.get(finish_reason, "end_turn")

            # Emit message_delta with stop_reason
            yield f"event: message_delta\ndata: {json.dumps({'type': 'message_delta', 'delta': {'stop_reason': stop_reason, 'stop_sequence': None}, 'usage': {'output_tokens': output_tokens}})}\n\n", None

            # Emit message_stop with final usage info
            yield f"event: message_stop\ndata: {json.dumps({'type': 'message_stop'})}\n\n", {"input_tokens": input_tokens, "output_tokens": output_tokens}
            break


# =============================================================================
# FastAPI Endpoints
# =============================================================================

@app.post("/v1/messages")
async def messages_endpoint(request: Request):
    """
    Handle Anthropic Messages API requests.
    Converts to LiteLLM format and forwards to OpenRouter.
    """
    from litellm import acompletion

    body = await request.json()

    # Convert request
    litellm_request = convert_anthropic_to_litellm(body, _current_model)

    # Check if streaming
    if litellm_request.get("stream"):
        # Streaming response
        async def generate():
            response = await acompletion(**litellm_request)
            input_tokens = 0
            output_tokens = 0

            async for chunk, usage_info in handle_streaming_with_usage(response):
                if usage_info:
                    input_tokens = usage_info.get("input_tokens", input_tokens)
                    output_tokens = usage_info.get("output_tokens", output_tokens)
                yield chunk

            # Track usage after stream completes
            _update_usage(input_tokens, output_tokens, 0.0)

        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            }
        )
    else:
        # Non-streaming response
        response = await acompletion(**litellm_request)

        # Convert to dict if needed
        if hasattr(response, "dict"):
            response = response.dict()
        elif hasattr(response, "model_dump"):
            response = response.model_dump()

        # Track usage
        usage = response.get("usage", {})
        input_tokens = usage.get("prompt_tokens", 0)
        output_tokens = usage.get("completion_tokens", 0)

        # Try to get cost from LiteLLM response (if available)
        cost = 0.0
        if hasattr(response, "_hidden_params"):
            cost = response._hidden_params.get("response_cost", 0.0)

        _update_usage(input_tokens, output_tokens, cost)

        anthropic_response = convert_litellm_to_anthropic(response)
        return anthropic_response


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "model": _current_model}


# =============================================================================
# Server Lifecycle
# =============================================================================

class ServerThread(threading.Thread):
    """Thread to run uvicorn server."""

    def __init__(self, config: uvicorn.Config):
        super().__init__(daemon=True)
        self.server = uvicorn.Server(config)
        self.config = config

    def run(self):
        asyncio.run(self.server.serve())

    def stop(self):
        self.server.should_exit = True


def start_proxy_server(
    model: str = "openrouter/openai/gpt-oss-120b",
    host: str = "127.0.0.1",
    port: int = 8765,
) -> int:
    """
    Start the proxy server in a background thread.

    Args:
        model: LiteLLM model string for OpenRouter
        host: Host to bind to
        port: Port to listen on

    Returns:
        Port number the server is running on
    """
    global _server_thread, _server_instance, _current_model

    # Stop existing server if running
    stop_proxy_server()

    _current_model = model

    config = uvicorn.Config(
        app=app,
        host=host,
        port=port,
        log_level="warning",
        access_log=False,
    )

    _server_thread = ServerThread(config)
    _server_instance = _server_thread.server
    _server_thread.start()

    # Wait for server to start
    for _ in range(50):  # 5 seconds max
        time.sleep(0.1)
        if _server_instance.started:
            break

    print(f"[Proxy] Started on http://{host}:{port} for model: {model}")
    return port


def stop_proxy_server():
    """Stop the proxy server if running."""
    global _server_thread, _server_instance

    if _server_thread and _server_thread.is_alive():
        if _server_instance:
            _server_instance.should_exit = True
        _server_thread.join(timeout=2.0)
        print("[Proxy] Stopped")

    _server_thread = None
    _server_instance = None
