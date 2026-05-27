"""
FastMCP application instance.

Kept in its own module so both tools.py and server.py can import
the same `mcp` object without circular dependencies.
"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("gdrive_obsidian_mcp")
