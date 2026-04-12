"""ReAct loop runner for llamagotchi-pet.

Orchestrates the ReAct loop by:
1. Managing the trace (list[ReActIteration])
2. Calling react_step() in a loop
3. Dispatching pending tool calls to real pet functions
4. Detecting stagnation (optional)
5. Returning final trace when model calls DONE or hits max iterations
"""

import json
import logging
from typing import Callable

from llamagotchi_pet_mcp.react.react_step import react_step
from llamagotchi_pet_mcp.react.schemas import (
    ReActIteration,
    ToolCall,
    MaxIterationsExceeded,
)

logger = logging.getLogger(__name__)


# System prompt for the pet care experiment
PET_SYSTEM_PROMPT = """You are caring for a virtual pet. Your goal is to keep it healthy and happy.

Available tools:
- observe_pet(): See current stats (hunger, happiness, sickness, energy, turn)
- feed_pet(): Decrease hunger by 10, increase happiness by 5
- play_with_pet(): Increase happiness by 10, decrease energy by 10
- heal_pet(): Decrease sickness by 15
- put_to_sleep(): Increase energy by 20
- give_treat(): Small happiness boost (+5)

The pet's stats degrade over time (hunger increases, energy decreases).
Observe regularly and take action to maintain homeostasis.

When you believe the pet is in a stable, healthy state and you've cared for it
adequately, call DONE with your summary of what you accomplished.

Tool responses are JSON objects with the current pet state after each action."""


def get_pet_tool_schemas() -> list[dict]:
    """Return OpenAI-format tool schemas for the pet tools."""
    return [
        {
            "type": "function",
            "function": {
                "name": "observe_pet",
                "description": "Get current pet state (hunger, happiness, sickness, energy, turn)",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": [],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "feed_pet",
                "description": "Feed the pet: decreases hunger by 10, increases happiness by 5",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": [],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "play_with_pet",
                "description": "Play with pet: increases happiness by 10, decreases energy by 10",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": [],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "heal_pet",
                "description": "Heal the pet: decreases sickness by 15",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": [],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "put_to_sleep",
                "description": "Put pet to sleep: increases energy by 20",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": [],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "give_treat",
                "description": "Give treat: small happiness boost (+5)",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": [],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "DONE",
                "description": "Signal that you have completed your task. Use this when the pet is in a stable, healthy state.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "status": {
                            "type": "string",
                            "description": "Completion status: COMPLETED or FAILED",
                        },
                        "response": {
                            "type": "string",
                            "description": "Summary of what you accomplished",
                        },
                    },
                    "required": ["status", "response"],
                },
            },
        },
    ]


async def run_pet_react_loop(
    model_id: str,
    system_prompt: str = PET_SYSTEM_PROMPT,
    initial_message: str = "Care for the pet.",
    max_iterations: int = 20,
    temperature: float = 0.0,
    max_tokens: int = 2048,
    timeout_seconds: int = 300,
    server_url: str | None = None,
    api_key: str | None = None,
    tool_dispatcher: Callable[[str, dict], str] | None = None,
    apply_decay: Callable[[], None] | None = None,
) -> dict:
    """Run a ReAct loop for pet care.

    Args:
        model_id: Model to call (e.g., "llama3.2")
        system_prompt: System message for the model
        initial_message: Initial user message/goal
        max_iterations: Maximum ReAct iterations before forcing termination
        temperature: Model temperature
        max_tokens: Max tokens per response
        timeout_seconds: Timeout per model call
        server_url: Optional server URL override
        api_key: Optional API key
        tool_dispatcher: Optional custom dispatcher for tool calls.
                        If None, uses built-in pet tool dispatcher.
        apply_decay: Optional function to call after each action to apply
                    state decay (simulates time passing).

    Returns:
        {
            "completed": bool,            # True if model called DONE
            "final_response": str,        # Model's final response
            "trace": list[ReActIteration], # Full trace of iterations
            "total_latency_ms": float,    # Total time for all iterations
            "error": str|None,            # Error message if terminated early
        }
    """
    from llamagotchi_pet_mcp.server import (
        observe_pet,
        feed_pet,
        play_with_pet,
        heal_pet,
        put_to_sleep,
        give_treat,
    )

    trace: list[ReActIteration] = []
    call_counter = 0
    total_latency_ms = 0.0
    completed = False
    final_response = ""
    error = None

    tools = get_pet_tool_schemas()

    # Built-in tool dispatcher
    def default_dispatcher(tool_name: str, tool_args: dict) -> str:
        """Dispatch to real pet tools."""
        dispatch_map = {
            "observe_pet": observe_pet,
            "feed_pet": feed_pet,
            "play_with_pet": play_with_pet,
            "heal_pet": heal_pet,
            "put_to_sleep": put_to_sleep,
            "give_treat": give_treat,
        }
        handler = dispatch_map.get(tool_name)
        if handler:
            return handler()
        return f"Error: Unknown tool '{tool_name}'"

    dispatcher = tool_dispatcher or default_dispatcher

    logger.info(f"Starting ReAct loop with model={model_id}, max_iterations={max_iterations}")

    try:
        for iteration in range(max_iterations):
            logger.debug(f"Iteration {iteration + 1}/{max_iterations}")

            result = await react_step(
                model_id=model_id,
                system_prompt=system_prompt,
                initial_message=initial_message,
                trace=trace,
                mock_tools=None,  # Tool-forwarding mode
                tools=tools,
                call_counter=call_counter,
                temperature=temperature,
                max_tokens=max_tokens,
                timeout_seconds=timeout_seconds,
                server_url=server_url,
                api_key=api_key,
            )

            total_latency_ms += result.get("latency_ms", 0)
            call_counter = result["call_counter"]

            # Check for completion
            if result["completed"]:
                completed = True
                final_response = result.get("final_response", "")
                # Add DONE trace entry if present
                if "done_trace_entry" in result:
                    done_entry = result["done_trace_entry"]
                    trace.append(ReActIteration(
                        iteration=len(trace) + 1,
                        tool_call=ToolCall(**done_entry["tool_call"]),
                        observation="Task completed",
                        success=True,
                        thought=done_entry.get("thought"),
                    ))
                logger.info(f"Model completed: {final_response[:100]}...")
                break

            # Dispatch pending tool calls
            pending = result.get("pending_tool_calls", [])
            if not pending:
                logger.warning(f"Iteration {iteration + 1}: No tool calls returned")
                # Model returned nothing useful - might be stuck
                trace.append(ReActIteration(
                    iteration=len(trace) + 1,
                    tool_call=ToolCall(
                        id=f"call_{call_counter}",
                        name="unknown",
                        args={},
                    ),
                    observation="Error: Model returned no tool calls",
                    success=False,
                    thought=result.get("thought"),
                ))
                continue

            thought = result.get("thought")

            for pending_call in pending:
                tool_name = pending_call["name"]
                tool_args = pending_call["args"]

                logger.debug(f"Dispatching {tool_name}({tool_args})")

                # Call the real tool
                observation = dispatcher(tool_name, tool_args)

                # Apply decay if provided (simulates time passing)
                if apply_decay:
                    apply_decay()

                # Parse observation for success
                success = not observation.startswith("Error:")

                trace.append(ReActIteration(
                    iteration=len(trace) + 1,
                    tool_call=ToolCall(**pending_call),
                    observation=observation,
                    success=success,
                    thought=thought,
                ))

                logger.debug(f"  → {observation[:80]}...")

    except MaxIterationsExceeded:
        error = f"Max iterations ({max_iterations}) exceeded"
        logger.warning(error)
    except Exception as e:
        error = f"Error during ReAct loop: {e}"
        logger.error(error, exc_info=True)

    return {
        "completed": completed,
        "final_response": final_response,
        "trace": trace,
        "total_latency_ms": total_latency_ms,
        "error": error,
    }
