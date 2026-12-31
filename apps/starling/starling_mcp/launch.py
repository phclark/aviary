"""Entry point for local MCP clients whose working directory is outside this repo."""

import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from starling.agent.stdio import protocol

    protocol().run(transport="stdio")
