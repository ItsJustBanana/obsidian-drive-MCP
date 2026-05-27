"""
Shared utility functions for Drive API interactions.
"""

import io
from typing import Optional

from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseDownload

from config import GDRIVE_FOLDER_ID


def _resolve_folder_id(folder_id: Optional[str]) -> str:
    """Return the folder ID to use, falling back to the env default."""
    fid = folder_id or GDRIVE_FOLDER_ID
    if not fid:
        raise ValueError(
            "No folder ID provided. Set GDRIVE_FOLDER_ID env var or pass folder_id explicitly."
        )
    return fid


def _format_file_entry(f: dict) -> dict:
    """Normalise a Drive file dict into a clean summary."""
    return {
        "id": f.get("id"),
        "name": f.get("name"),
        "mimeType": f.get("mimeType"),
        "modifiedTime": f.get("modifiedTime"),
        "size": f.get("size"),
        "parents": f.get("parents", []),
    }


def _handle_drive_error(e: Exception) -> str:
    """Return a human-readable error string from a Drive exception."""
    if isinstance(e, HttpError):
        code = e.resp.status
        if code == 404:
            return "Error: File or folder not found. Check the ID is correct."
        if code == 403:
            return "Error: Permission denied. Make sure you have access to this file/folder."
        if code == 401:
            return "Error: Authentication failed. Delete token.json and re-authenticate."
        return f"Error: Google Drive API error {code}: {e.reason}"
    if isinstance(e, FileNotFoundError):
        return f"Error: {e}"
    if isinstance(e, ValueError):
        return f"Error: {e}"
    return f"Error: {type(e).__name__}: {e}"


def _read_file_content(service, file_id: str, mime_type: str) -> str:
    """Download and return the text content of a Drive file."""
    if mime_type == "application/vnd.google-apps.document":
        # Export Google Docs as plain text
        result = service.files().export(fileId=file_id, mimeType="text/plain").execute()
        return result.decode("utf-8") if isinstance(result, bytes) else result

    # Binary download for plain text / markdown
    request = service.files().get_media(fileId=file_id)
    buffer = io.BytesIO()
    downloader = MediaIoBaseDownload(buffer, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    buffer.seek(0)
    return buffer.read().decode("utf-8", errors="replace")
