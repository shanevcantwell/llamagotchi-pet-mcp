#!/usr/bin/env python3
"""MCP server for llamagotchi-pet-mcp."""

import logging
import os
from typing import Any

import mcp.server as mcp_server
import mcp.types as mcp_types
from mcp.server.models import InitializationOptions

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class LlamaGotchiPet:
    """Tamagotchi-like pet state manager."""

    def __init__(self, initial_state: dict[str, int] | None = None):
        """Initialize pet state with optional custom values."""
        # Default state values
        self.state = {
            "hunger": 50,
            "happiness": 50,
            "sickness": 0,
            "energy": 50,
            "turn": 1
        }

        # Override with provided initial state
        if initial_state:
            for key, value in initial_state.items():
                if key in self.state:
                    self.state[key] = max(0, min(100, value))  # Clamp to 0-100

        logger.info(f"Initialized pet state: {self.state}")

    def _clamp_state(self):
        """Ensure all state values are within 0-100 range."""
        for key in ["hunger", "happiness", "sickness", "energy"]:
            if key in self.state:
                self.state[key] = max(0, min(100, self.state[key]))

    def observe_pet(self) -> dict[str, int]:
        """Return current pet state."""
        logger.debug(f"Observing pet state: {self.state}")
        return self.state.copy()

    def feed_pet(self) -> dict[str, int]:
        """Feed the pet: decreases hunger, increases happiness."""
        logger.info("Feeding pet")
        self.state["hunger"] = max(0, self.state["hunger"] - 10)
        self.state["happiness"] = min(100, self.state["happiness"] + 5)
        self._clamp_state()
        logger.debug(f"Pet state after feeding: {self.state}")
        return self.state.copy()

    def play_with_pet(self) -> dict[str, int]:
        """Play with pet: increases happiness, decreases energy."""
        logger.info("Playing with pet")
        self.state["happiness"] = min(100, self.state["happiness"] + 10)
        self.state["energy"] = max(0, self.state["energy"] - 10)
        self._clamp_state()
        logger.debug(f"Pet state after playing: {self.state}")
        return self.state.copy()

    def heal_pet(self) -> dict[str, int]:
        """Heal the pet: decreases sickness."""
        logger.info("Healing pet")
        self.state["sickness"] = max(0, self.state["sickness"] - 15)
        self._clamp_state()
        logger.debug(f"Pet state after healing: {self.state}")
        return self.state.copy()

    def put_to_sleep(self) -> dict[str, int]:
        """Put pet to sleep: increases energy."""
        logger.info("Putting pet to sleep")
        self.state["energy"] = min(100, self.state["energy"] + 20)
        self._clamp_state()
        logger.debug(f"Pet state after sleeping: {self.state}")
        return self.state.copy()

    def give_treat(self) -> dict[str, int]:
        """Give treat: small happiness boost."""
        logger.info("Giving treat to pet")
        self.state["happiness"] = min(100, self.state["happiness"] + 5)
        self._clamp_state()
        logger.debug(f"Pet state after treat: {self.state}")
        return self.state.copy()

# Pet instance - will be initialized in main or can be replaced for testing
pet = None

def get_pet() -> LlamaGotchiPet:
    """Get the pet instance, initializing if necessary."""
    global pet
    if pet is None:
        pet = LlamaGotchiPet()
    return pet

def set_pet_instance(new_pet: LlamaGotchiPet):
    """Set the pet instance (useful for testing)."""
    global pet
    pet = new_pet

def serve() -> None:
    """Start the MCP server."""
    logger = logging.getLogger(__name__)

    # Create server
    server = mcp_server.Server("llamagotchi-pet")

    @server.list_tools()
    async def handle_list_tools() -> list[mcp_types.Tool]:
        """List available tools."""
        logger.info("Listing available tools")
        return [
            mcp_types.Tool(
                name="observe_pet",
                description="Get current pet state (hunger, happiness, sickness, energy, turn)",
                inputSchema=mcp_types.ToolInputSchema(
                    type="object",
                    properties={},
                ),
            ),
            mcp_types.Tool(
                name="feed_pet",
                description="Feed the pet: decreases hunger by 10, increases happiness by 5",
                inputSchema=mcp_types.ToolInputSchema(
                    type="object",
                    properties={},
                ),
            ),
            mcp_types.Tool(
                name="play_with_pet",
                description="Play with pet: increases happiness by 10, decreases energy by 10",
                inputSchema=mcp_types.ToolInputSchema(
                    type="object",
                    properties={},
                ),
            ),
            mcp_types.Tool(
                name="heal_pet",
                description="Heal the pet: decreases sickness by 15",
                inputSchema=mcp_types.ToolInputSchema(
                    type="object",
                    properties={},
                ),
            ),
            mcp_types.Tool(
                name="put_to_sleep",
                description="Put pet to sleep: increases energy by 20",
                inputSchema=mcp_types.ToolInputSchema(
                    type="object",
                    properties={},
                ),
            ),
            mcp_types.Tool(
                name="give_treat",
                description="Give treat: small happiness boost (+5)",
                inputSchema=mcp_types.ToolInputSchema(
                    type="object",
                    properties={},
                ),
            ),
        ]

    @server.call_tool()
    async def handle_call_tool(
        name: str, arguments: dict | None
    ) -> list[mcp_types.TextContent | mcp_types.ImageContent | mcp_types.EmbeddedResource]:
        """Handle tool calls."""
        logger.info(f"Received tool call: {name} with arguments: {arguments}")

        try:
            pet_instance = get_pet()
            if name == "observe_pet":
                result = pet_instance.observe_pet()
            elif name == "feed_pet":
                result = pet_instance.feed_pet()
            elif name == "play_with_pet":
                result = pet_instance.play_with_pet()
            elif name == "heal_pet":
                result = pet_instance.heal_pet()
            elif name == "put_to_sleep":
                result = pet_instance.put_to_sleep()
            elif name == "give_treat":
                result = pet_instance.give_treat()
            else:
                raise ValueError(f"Unknown tool: {name}")

            # Return result as JSON text
            import json
            result_text = json.dumps(result)
            logger.debug(f"Returning result: {result_text}")
            return [mcp_types.TextContent(type="text", text=result_text)]

        except Exception as e:
            logger.error(f"Error handling tool call {name}: {e}")
            raise

    # Run the server
    logger.info("Starting llamagotchi-pet MCP server...")
    mcp_server.serve(
        server,
        mcp_types.StdioServerParameters(),
        InitializationOptions(
            server_name="llamagotchi-pet",
            server_version="0.1.0",
        ),
    )

if __name__ == "__main__":
    serve()