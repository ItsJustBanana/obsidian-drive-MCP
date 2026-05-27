# Obsidian Google Drive MCP

Connect Claude to your Obsidian notes stored in Google Drive. Read, write, search, and manage your markdown files directly from Claude.

## Tools Available

| Tool | Description |
|------|-------------|
| `gdrive_list_notes` | List files in your notes folder (with optional name filter) |
| `gdrive_read_note` | Read full content of a note by name or ID |
| `gdrive_write_note` | Create or overwrite a note |
| `gdrive_append_note` | Append text to an existing note |
| `gdrive_search_notes` | Full-text search across all notes |
| `gdrive_delete_note` | Move a note to trash (or permanently delete) |
| `gdrive_create_folder` | Create a sub-folder in your notes folder |

---

## Setup Guide

### Step 1 — Install dependencies

```bash
cd obsidian-gdrive-mcp
pip install -r requirements.txt
```

### Step 2 — Create a Google Cloud project

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create a new project (or select an existing one)
3. Go to **APIs & Services → Library**
4. Search for **Google Drive API** and click **Enable**

### Step 3 — Create OAuth2 credentials

1. Go to **APIs & Services → Credentials**
2. Click **Create Credentials → OAuth client ID**
3. Select **Desktop app** as the application type
4. Give it a name (e.g. "Obsidian MCP")
5. Click **Create**, then **Download JSON**
6. Rename the downloaded file to `credentials.json`
7. Place it in the same folder as `server.py`

> **First time only:** You'll also need to add your Google account as a test user under **OAuth consent screen → Test users** (while the app is in "Testing" mode).

### Step 4 — Find your Google Drive folder ID

Open your Obsidian notes folder in Google Drive. The URL will look like:

```
https://drive.google.com/drive/folders/1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs
```

The long string at the end (`1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs`) is your **folder ID**.

### Step 5 — Authorize access (first run)

Run the server once manually to complete OAuth:

```bash
GDRIVE_FOLDER_ID=your_folder_id_here python server.py
```

A browser window will open — log in with your Google account and grant access. A `token.json` file is saved for future use.

### Step 6 — Configure Claude Desktop

Edit your Claude Desktop config file:

- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

Add the following (update the path and folder ID):

```json
{
  "mcpServers": {
    "obsidian-gdrive": {
      "command": "python",
      "args": ["/absolute/path/to/obsidian-gdrive-mcp/server.py"],
      "env": {
        "GDRIVE_FOLDER_ID": "your_folder_id_here"
      }
    }
  }
}
```

Restart Claude Desktop. You should see the Google Drive tools available.

---

## Example prompts

Once connected, you can ask Claude things like:

- *"List all my notes"*
- *"Read my note called 'Project Ideas.md'"*
- *"Search my notes for anything about Python"*
- *"Create a new note called 'Meeting Notes.md' with today's date as a heading"*
- *"Append a new task to my 'Todo.md' file"*
- *"Move the note 'Old Draft.md' to trash"*

---

## Notes

- `token.json` stores your OAuth token — keep it private and don't commit it to git
- The MCP uses `trash_only=True` by default for deletes (recoverable from Drive trash)
- Google Docs files are supported as read-only (exported as plain text)
- Sub-folder listing requires `include_subfolders=true` in `gdrive_list_notes`
