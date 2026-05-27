"""
Google Drive Obsidian Notes MCP Server

Connects Claude to a Google Drive folder containing Obsidian notes,
enabling read and write access to markdown files.

Setup:
    1. Create a Google Cloud project and enable the Drive API
    2. Create OAuth2 credentials (Desktop app) and download as credentials.json
    3. Place credentials.json in the same directory as this file
    4. Set GDRIVE_FOLDER_ID env var to your notes folder ID
    5. Run: pip install -r requirements.txt
    6. First run will open a browser to authorize access

Usage with Claude Desktop:
    Add to claude_desktop_config.json:
    {
        "mcpServers": {
            "obsidian-gdrive": {
                "command": "python",
                "args": ["/path/to/server.py"],
                "env": {
                    "GDRIVE_FOLDER_ID": "your_folder_id_here"
                }
            }
        }
    }

Project layout:
    server.py   — entry point (this file)
    app.py      — FastMCP instance
    config.py   — constants and env vars
    auth.py     — Google Drive OAuth2 authentication
    helpers.py  — shared utility functions
    models.py   — Pydantic input models
    tools.py    — MCP tool handlers
"""

from app import mcp
import tools  # noqa: F401 — importing registers all @mcp.tool() handlers

if __name__ == "__main__":
    mcp.run()
