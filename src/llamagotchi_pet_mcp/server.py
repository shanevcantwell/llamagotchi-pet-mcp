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

# FastMCP server instance - created with default settings
# Will be reconfigured by __main__.py if needed
app = FastMCP("llamagotchi-pet")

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


def create_app(host: str = "127.0.0.1", port: int = 8000) -> FastMCP:
    """Create a FastMCP app with the specified host and port."""
    return FastMCP(
        name="llamagotchi-pet",
        host=host,
        port=port,
    )


@app.tool()
def observe_pet() -> str:
    """Get current pet state (hunger, happiness, sickness, energy, turn)."""
    logger.debug(f"Observing pet state: {_pet_state}")
    return json.dumps(get_pet_state())


@app.tool()
def feed_pet() -> str:
    """Feed the pet: decreases hunger by 10, increases happiness by 5."""
    logger.info("Feeding pet")
    _pet_state["hunger"] = max(0, _pet_state["hunger"] - 10)
    _pet_state["happiness"] = min(100, _pet_state["happiness"] + 5)
    _clamp_state()
    logger.debug(f"Pet state after feeding: {_pet_state}")
    return json.dumps(get_pet_state())


@app.tool()
def play_with_pet() -> str:
    """Play with pet: increases happiness by 10, decreases energy by 10."""
    logger.info("Playing with pet")
    _pet_state["happiness"] = min(100, _pet_state["happiness"] + 10)
    _pet_state["energy"] = max(0, _pet_state["energy"] - 10)
    _clamp_state()
    logger.debug(f"Pet state after playing: {_pet_state}")
    return json.dumps(get_pet_state())


@app.tool()
def heal_pet() -> str:
    """Heal the pet: decreases sickness by 15."""
    logger.info("Healing pet")
    _pet_state["sickness"] = max(0, _pet_state["sickness"] - 15)
    _clamp_state()
    logger.debug(f"Pet state after healing: {_pet_state}")
    return json.dumps(get_pet_state())


@app.tool()
def put_to_sleep() -> str:
    """Put pet to sleep: increases energy by 20."""
    logger.info("Putting pet to sleep")
    _pet_state["energy"] = min(100, _pet_state["energy"] + 20)
    _clamp_state()
    logger.debug(f"Pet state after sleeping: {_pet_state}")
    return json.dumps(get_pet_state())


@app.tool()
def give_treat() -> str:
    """Give treat: small happiness boost (+5)."""
    logger.info("Giving treat to pet")
    _pet_state["happiness"] = min(100, _pet_state["happiness"] + 5)
    _clamp_state()
    logger.debug(f"Pet state after treat: {_pet_state}")
    return json.dumps(get_pet_state())
