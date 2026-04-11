#!/usr/bin/env python3
"""Entry point for llamagotchi-pet-mcp."""

import argparse
import logging
import os

from .server import create_app, init_pet_state


def main():
    """Main entry point with argument parsing."""
    parser = argparse.ArgumentParser(
        description="llamagotchi-pet-mcp - A Tamagotchi-like pet MCP server"
    )
    parser.add_argument("--hunger", type=int, help="Initial hunger value (0-100)")
    parser.add_argument("--happiness", type=int, help="Initial happiness value (0-100)")
    parser.add_argument("--sickness", type=int, help="Initial sickness value (0-100)")
    parser.add_argument("--energy", type=int, help="Initial energy value (0-100)")
    parser.add_argument("--turn", type=int, help="Initial turn value")
    parser.add_argument("--log-level", default="INFO", help="Logging level (DEBUG, INFO, WARNING, ERROR)")
    parser.add_argument(
        "--transport",
        choices=["stdio", "sse"],
        default="stdio",
        help="Transport mode (stdio or sse)"
    )
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to for SSE mode")
    parser.add_argument("--port", type=int, default=8086, help="Port to bind to for SSE mode")

    args = parser.parse_args()

    # Set up logging
    logging.basicConfig(
        level=getattr(logging, args.log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logger = logging.getLogger(__name__)

    # Parse initial state from arguments and environment variables
    initial_state = {}

    # Command line arguments override environment variables
    if args.hunger is not None:
        initial_state["hunger"] = args.hunger
    if args.happiness is not None:
        initial_state["happiness"] = args.happiness
    if args.sickness is not None:
        initial_state["sickness"] = args.sickness
    if args.energy is not None:
        initial_state["energy"] = args.energy
    if args.turn is not None:
        initial_state["turn"] = args.turn

    # Environment variables as fallback
    env_mapping = {
        "LLAMAGOTCHI_INIT_HUNGER": "hunger",
        "LLAMAGOTCHI_INIT_HAPPINESS": "happiness",
        "LLAMAGOTCHI_INIT_SICKNESS": "sickness",
        "LLAMAGOTCHI_INIT_ENERGY": "energy",
        "LLAMAGOTCHI_INIT_TURN": "turn",
    }

    for env_var, state_key in env_mapping.items():
        if state_key not in initial_state:
            env_val = os.environ.get(env_var)
            if env_val is not None:
                try:
                    initial_state[state_key] = int(env_val)
                except ValueError:
                    logger.warning(f"Invalid value for {env_var}: {env_val}")

    # Initialize pet state
    init_pet_state(initial_state if initial_state else None)

    logger.info(f"Starting server with initial state: {args.transport} mode")

    # Create and run the server with the specified transport
    if args.transport == "sse":
        logger.info(f"SSE mode: http://{args.host}:{args.port}/sse")
        app = create_app(host=args.host, port=args.port)
        app.run(transport="sse")
    else:
        logger.info("Stdio mode")
        app = create_app()
        app.run(transport="stdio")


if __name__ == "__main__":
    main()
