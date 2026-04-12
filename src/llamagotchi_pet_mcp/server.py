#!/usr/bin/env python3
"""MCP server for llamagotchi-pet-mcp using FastMCP."""

import json
import logging
from mcp.server.fastmcp import FastMCP

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# FastMCP server instance - created lazily with configurable host/port
_app_host: str = "0.0.0.0"
_app_port: int = 8000
_app_json_response: bool = True
_app: FastMCP | None = None
_tool_functions: list[callable] = []  # Store tool functions to register later


def _get_or_create_app() -> FastMCP:
    """Internal helper to get or create the app instance."""
    global _app
    if _app is None:
        _app = FastMCP("llamagotchi-pet", host=_app_host, port=_app_port, json_response=_app_json_response)
        # Register any deferred tools
        for tool_func in _tool_functions:
            _app.tool()(tool_func)
        _tool_functions.clear()
    return _app


def tool(func: callable) -> callable:
    """Decorator to register a tool. Works before or after app creation."""
    global _tool_functions
    # If app exists, register directly; otherwise defer
    if _app is not None:
        _app.tool()(func)
    else:
        _tool_functions.append(func)
    return func


# Lazy app property - creates app on first access
class _AppProxy:
    """Proxy that creates the app on first access with configured settings."""
    def __getattr__(self, name: str):
        return getattr(_get_or_create_app(), name)


app: FastMCP = _AppProxy()  # type: ignore

# Pet state - will be initialized by __main__.py
_pet_state = None


def init_pet_state(initial_state: dict[str, int] | None = None) -> None:
    """Initialize the pet state with optional custom values."""
    global _pet_state

    # Default state values
    _pet_state = {
        "hunger": 50,
        "happiness": 50,
        "sickness": 0,
        "energy": 50,
        "turn": 1
    }

    # Override with provided initial state
    if initial_state:
        for key, value in initial_state.items():
            if key in _pet_state:
                _pet_state[key] = max(0, min(100, value))  # Clamp to 0-100

    logger.info(f"Initialized pet state: {_pet_state}")


def get_pet_state() -> dict[str, int]:
    """Get current pet state."""
    if _pet_state is None:
        init_pet_state()
    return _pet_state.copy()


def _clamp_state() -> None:
    """Ensure all state values are within 0-100 range."""
    for key in ["hunger", "happiness", "sickness", "energy"]:
        if key in _pet_state:
            _pet_state[key] = max(0, min(100, _pet_state[key]))


def apply_decay() -> None:
    """Apply state decay (simulates time passing).

    Called after each action in the ReAct loop to make the pet's
    stats deteriorate over time, creating the need for ongoing care.
    """
    if _pet_state is None:
        return
    _pet_state["hunger"] = min(100, _pet_state["hunger"] + 5)
    _pet_state["energy"] = max(0, _pet_state["energy"] - 3)
    _pet_state["sickness"] = min(100, _pet_state["sickness"] + 1)
    _pet_state["turn"] += 1
    _clamp_state()
    logger.debug(f"Applied decay, new state: {_pet_state}")


def set_app_config(host: str, port: int, json_response: bool = True) -> None:
    """Set host/port before the app is first accessed. Must be called before importing tools."""
    global _app_host, _app_port, _app_json_response
    _app_host = host
    _app_port = port
    _app_json_response = json_response


@tool
def observe_pet() -> str:
    """Get current pet state (hunger, happiness, sickness, energy, turn)."""
    logger.debug(f"Observing pet state: {_pet_state}")
    return json.dumps(get_pet_state())


@tool
def feed_pet() -> str:
    """Feed the pet: decreases hunger by 10, increases happiness by 5."""
    logger.info("Feeding pet")
    _pet_state["hunger"] = max(0, _pet_state["hunger"] - 10)
    _pet_state["happiness"] = min(100, _pet_state["happiness"] + 5)
    _clamp_state()
    logger.debug(f"Pet state after feeding: {_pet_state}")
    return json.dumps(get_pet_state())


@tool
def play_with_pet() -> str:
    """Play with pet: increases happiness by 10, decreases energy by 10."""
    logger.info("Playing with pet")
    _pet_state["happiness"] = min(100, _pet_state["happiness"] + 10)
    _pet_state["energy"] = max(0, _pet_state["energy"] - 10)
    _clamp_state()
    logger.debug(f"Pet state after playing: {_pet_state}")
    return json.dumps(get_pet_state())


@tool
def heal_pet() -> str:
    """Heal the pet: decreases sickness by 15."""
    logger.info("Healing pet")
    _pet_state["sickness"] = max(0, _pet_state["sickness"] - 15)
    _clamp_state()
    logger.debug(f"Pet state after healing: {_pet_state}")
    return json.dumps(get_pet_state())


@tool
def put_to_sleep() -> str:
    """Put pet to sleep: increases energy by 20."""
    logger.info("Putting pet to sleep")
    _pet_state["energy"] = min(100, _pet_state["energy"] + 20)
    _clamp_state()
    logger.debug(f"Pet state after sleeping: {_pet_state}")
    return json.dumps(get_pet_state())


@tool
def give_treat() -> str:
    """Give treat: small happiness boost (+5)."""
    logger.info("Giving treat to pet")
    _pet_state["happiness"] = min(100, _pet_state["happiness"] + 5)
    _clamp_state()
    logger.debug(f"Pet state after treat: {_pet_state}")
    return json.dumps(get_pet_state())


@tool
async def run_pet_game(
    model_id: str = "llama3.2",
    initial_message: str = "Care for the pet.",
    max_iterations: int = 20,
    temperature: float = 0.7,
) -> str:
    """Run a full ReAct loop session for pet care.

    An LLM will interact with the pet tools in a ReAct loop,
    observing the pet's state and taking actions to keep it healthy.

    Args:
        model_id: Model to use (e.g., "llama3.2", "gemma-2-9b")
        initial_message: Initial goal/message for the model
        max_iterations: Maximum ReAct iterations before forcing termination
        temperature: Model temperature (0.0 = deterministic, 1.0 = creative)

    Returns:
        JSON string with:
        - completed: bool (True if model called DONE)
        - final_response: str (model's final summary)
        - trace: list of iterations with tool calls and observations
        - total_latency_ms: float (total time for all iterations)
        - error: str or None (error message if terminated early)
    """
    from llamagotchi_pet_mcp.react.runner import run_pet_react_loop, PET_SYSTEM_PROMPT

    logger.info(
        f"Running pet game: model={model_id}, max_iterations={max_iterations}, "
        f"temperature={temperature}"
    )

    result = await run_pet_react_loop(
        model_id=model_id,
        system_prompt=PET_SYSTEM_PROMPT,
        initial_message=initial_message,
        max_iterations=max_iterations,
        temperature=temperature,
        apply_decay=apply_decay,  # Apply decay after each action
    )

    logger.info(
        f"Pet game completed: {result['completed']}, "
        f"iterations={len(result['trace'])}, error={result.get('error')}"
    )

    return json.dumps(result, default=str)
