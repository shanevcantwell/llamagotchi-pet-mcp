"""
Local model adapter for llamagotchi-pet.

Provides a simple OpenAI-compatible client for calling local models
via llama-server, LM Studio, or any OpenAI-compatible backend.
"""

import json
import logging
import os
import time
from typing import AsyncGenerator, Optional

import httpx

logger = logging.getLogger(__name__)


class ModelAdapterError(Exception):
    """Error from the model adapter."""
    pass


LATENCY_SENTINEL = "__LATENCY_MS__:"


def parse_latency_sentinel(chunk: str) -> Optional[float]:
    """Extract latency_ms from adapter sentinel chunk, or None if not a sentinel."""
    if not chunk.startswith(LATENCY_SENTINEL):
        return None
    try:
        return float(chunk[len(LATENCY_SENTINEL):])
    except ValueError:
        return None


def _normalize_tools_for_openai(tools: list[dict]) -> list[dict]:
    """Normalize tool definitions to OpenAI format."""
    normalized = []
    for tool in tools:
        if tool.get("type") == "function" and "function" in tool:
            normalized.append(tool)
        else:
            normalized.append({"type": "function", "function": tool})
    return normalized


async def complete_stream(
    model_id: str,
    messages: list[dict],
    temperature: float = 0.7,
    max_tokens: int = 2048,
    timeout_seconds: int = 300,
    tools: Optional[list[dict]] = None,
    seed: Optional[int] = None,
    repeat_penalty: Optional[float] = None,
    response_format: Optional[dict] = None,
    api_key: Optional[str] = None,
    server_url: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    """
    Stream a completion from an OpenAI-compatible model server.

    Args:
        model_id: Model to call
        messages: Chat messages
        temperature: Sampling temperature
        max_tokens: Max tokens to generate
        timeout_seconds: Request timeout
        tools: Optional tool definitions for function calling
        seed: Optional random seed
        repeat_penalty: Optional repeat penalty
        response_format: Optional response format schema
        api_key: Optional API key for authentication
        server_url: Server URL (defaults to LMSTUDIO_API_KEY or http://localhost:1234)

    Yields:
        Text chunks, tool call sentinels (__TOOL_CALLS__:...),
        and latency sentinel (__LATENCY_MS__:...)
    """
    if server_url is None:
        server_url = os.environ.get("LMSTUDIO_API_KEY", "http://localhost:1234")
        # If it looks like an API key (not a URL), use default URL
        if not server_url.startswith("http"):
            server_url = "http://localhost:1234"

    api_key = api_key or os.environ.get("LMSTUDIO_API_KEY")

    payload = {
        "model": model_id,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": True,
    }
    if tools:
        payload["tools"] = _normalize_tools_for_openai(tools)
    if seed is not None:
        payload["seed"] = int(seed)
    if repeat_penalty is not None and repeat_penalty != 1.0:
        payload["repeat_penalty"] = float(repeat_penalty)
    if response_format is not None:
        payload["response_format"] = response_format

    headers = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    start_time = time.time()

    async with httpx.AsyncClient(timeout=timeout_seconds) as client:
        try:
            async with client.stream(
                "POST",
                f"{server_url}/v1/chat/completions",
                json=payload,
                headers=headers if headers else None,
            ) as response:
                if response.status_code in (401, 403):
                    raise ModelAdapterError(
                        f"Authentication failed for {model_id} at {server_url}"
                    )
                if response.status_code >= 400:
                    error_body = await response.aread()
                    try:
                        error_data = json.loads(error_body)
                        error = error_data.get("error", {})
                        if isinstance(error, dict):
                            msg = error.get("message", str(error_body[:200]))
                        else:
                            msg = str(error)
                    except Exception:
                        msg = error_body.decode()[:200]
                    raise ModelAdapterError(f"Inference error for {model_id}: {msg}")

                # Accumulate tool calls until stream completes
                tool_call_accumulator: dict[int, dict] = {}
                stream_done = False
                has_content = False

                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            stream_done = True
                            break
                        try:
                            chunk = json.loads(data)
                            delta = chunk.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                has_content = True
                                yield content
                            # Accumulate tool calls
                            tool_calls = delta.get("tool_calls", [])
                            for tc in tool_calls:
                                has_content = True
                                idx = tc.get("index", 0)
                                func = tc.get("function", {})
                                if idx not in tool_call_accumulator:
                                    tool_call_accumulator[idx] = {"name": "", "arguments": ""}
                                if func.get("name"):
                                    tool_call_accumulator[idx]["name"] = func["name"]
                                if func.get("arguments"):
                                    tool_call_accumulator[idx]["arguments"] += func["arguments"]
                        except json.JSONDecodeError:
                            continue

                # Detect aborted stream
                if not stream_done and not has_content:
                    raise ModelAdapterError(f"Stream aborted for {model_id} (no [DONE], no content)")

                # Yield structured tool call sentinel
                if tool_call_accumulator:
                    structured = [
                        {"name": tc["name"], "arguments": tc["arguments"]}
                        for tc in tool_call_accumulator.values()
                        if tc["name"]
                    ]
                    if structured:
                        yield f"__TOOL_CALLS__:{json.dumps(structured)}"

                # Yield accumulated tool calls as markdown (for UI display)
                for tc_data in tool_call_accumulator.values():
                    if tc_data["name"]:
                        yield f"\n**Tool Call:** `{tc_data['name']}`\n"
                    if tc_data["arguments"]:
                        yield f"```json\n{tc_data['arguments']}\n```\n"

        except httpx.ConnectError as e:
            raise ModelAdapterError(
                f"Could not connect to server at {server_url}: {e}. "
                "Check that your inference server is running."
            ) from e
        except httpx.TimeoutException as e:
            raise ModelAdapterError(f"Request timed out after {timeout_seconds}s") from e

    # Yield latency sentinel
    latency_ms = (time.time() - start_time) * 1000
    yield f"{LATENCY_SENTINEL}{latency_ms}"
