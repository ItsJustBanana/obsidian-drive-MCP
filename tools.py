"""
MCP tool definitions for the Google Drive Obsidian Notes server.

Each tool is registered on the shared `mcp` instance via the @mcp.tool()
decorator. Importing this module is enough to trigger registration.
"""

import json
from typing import List

from googleapiclient.http import MediaInMemoryUpload

from app import mcp
from auth import get_drive_service
from helpers import (
    _format_file_entry,
    _handle_drive_error,
    _read_file_content,
    _resolve_folder_id,
)
from models import (
    AppendNoteInput,
    CreateFolderInput,
    DeleteNoteInput,
    ListNotesInput,
    ReadNoteInput,
    SearchNotesInput,
    WriteNoteInput,
)


@mcp.tool(
    name="gdrive_list_notes",
    annotations={
        "title": "List Notes in Google Drive Folder",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def gdrive_list_notes(params: ListNotesInput) -> str:
    """List files in the Obsidian Google Drive folder.

    Returns file names, IDs, MIME types, and modification times.
    Supports optional name filtering and recursive sub-folder listing.

    Args:
        params (ListNotesInput): folder_id, query filter, include_subfolders, limit.

    Returns:
        str: JSON list of file metadata objects.
    """
    try:
        service = get_drive_service()
        folder_id = _resolve_folder_id(params.folder_id)

        def _list_in_folder(fid: str) -> List[dict]:
            q = f"'{fid}' in parents and trashed = false"
            results = (
                service.files()
                .list(
                    q=q,
                    fields="files(id,name,mimeType,modifiedTime,size,parents)",
                    pageSize=min(params.limit, 1000),
                    orderBy="name",
                )
                .execute()
            )
            files = results.get("files", [])
            all_files = []
            for f in files:
                if f["mimeType"] == "application/vnd.google-apps.folder":
                    if params.include_subfolders:
                        all_files.extend(_list_in_folder(f["id"]))
                else:
                    all_files.append(_format_file_entry(f))
            return all_files

        files = _list_in_folder(folder_id)

        if params.query:
            q_lower = params.query.lower()
            files = [f for f in files if q_lower in f["name"].lower()]

        files = files[: params.limit]

        return json.dumps(
            {"total": len(files), "folder_id": folder_id, "files": files}, indent=2
        )
    except Exception as e:
        return _handle_drive_error(e)


@mcp.tool(
    name="gdrive_read_note",
    annotations={
        "title": "Read Note Content from Google Drive",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def gdrive_read_note(params: ReadNoteInput) -> str:
    """Read the full text content of a note from Google Drive.

    Accepts either a file_id directly or a file_name to look up.
    Works with .md, .txt, and Google Docs files.

    Args:
        params (ReadNoteInput): file_id or file_name, optional folder_id.

    Returns:
        str: JSON with file metadata and full text content.
    """
    try:
        service = get_drive_service()

        if not params.file_id and not params.file_name:
            return "Error: Provide either file_id or file_name."

        file_id = params.file_id
        file_meta = None

        if not file_id:
            # Look up by name
            folder_id = _resolve_folder_id(params.folder_id)
            escaped = params.file_name.replace("'", "\\'")
            q = f"name = '{escaped}' and '{folder_id}' in parents and trashed = false"
            results = (
                service.files()
                .list(q=q, fields="files(id,name,mimeType,modifiedTime,size)", pageSize=5)
                .execute()
            )
            files = results.get("files", [])
            if not files:
                return f"Error: File '{params.file_name}' not found in folder {folder_id}."
            file_meta = files[0]
            file_id = file_meta["id"]

        if not file_meta:
            file_meta = (
                service.files()
                .get(fileId=file_id, fields="id,name,mimeType,modifiedTime,size")
                .execute()
            )

        mime_type = file_meta.get("mimeType", "text/plain")
        content = _read_file_content(service, file_id, mime_type)

        return json.dumps(
            {
                "id": file_meta["id"],
                "name": file_meta.get("name"),
                "mimeType": mime_type,
                "modifiedTime": file_meta.get("modifiedTime"),
                "size": file_meta.get("size"),
                "content": content,
            },
            indent=2,
        )
    except Exception as e:
        return _handle_drive_error(e)


@mcp.tool(
    name="gdrive_write_note",
    annotations={
        "title": "Write / Update a Note in Google Drive",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
async def gdrive_write_note(params: WriteNoteInput) -> str:
    """Create or overwrite a note in the Google Drive folder.

    If overwrite=True and a file with the same name exists, its content is
    replaced. Otherwise a new file is created.

    Args:
        params (WriteNoteInput): file_name, content, folder_id, overwrite.

    Returns:
        str: JSON with the resulting file ID, name, and action taken.
    """
    try:
        service = get_drive_service()
        folder_id = _resolve_folder_id(params.folder_id)

        mime_type = "text/markdown" if params.file_name.endswith(".md") else "text/plain"
        media = MediaInMemoryUpload(
            params.content.encode("utf-8"), mimetype=mime_type, resumable=False
        )

        existing_id = None
        if params.overwrite:
            escaped = params.file_name.replace("'", "\\'")
            q = f"name = '{escaped}' and '{folder_id}' in parents and trashed = false"
            results = (
                service.files()
                .list(q=q, fields="files(id,name)", pageSize=5)
                .execute()
            )
            files = results.get("files", [])
            if files:
                existing_id = files[0]["id"]

        if existing_id:
            updated = (
                service.files()
                .update(fileId=existing_id, media_body=media, fields="id,name,modifiedTime")
                .execute()
            )
            return json.dumps(
                {
                    "action": "updated",
                    "id": updated["id"],
                    "name": updated.get("name"),
                    "modifiedTime": updated.get("modifiedTime"),
                },
                indent=2,
            )
        else:
            file_meta = {
                "name": params.file_name,
                "parents": [folder_id],
                "mimeType": mime_type,
            }
            created = (
                service.files()
                .create(body=file_meta, media_body=media, fields="id,name,modifiedTime")
                .execute()
            )
            return json.dumps(
                {
                    "action": "created",
                    "id": created["id"],
                    "name": created.get("name"),
                    "modifiedTime": created.get("modifiedTime"),
                },
                indent=2,
            )
    except Exception as e:
        return _handle_drive_error(e)


@mcp.tool(
    name="gdrive_append_note",
    annotations={
        "title": "Append Text to an Existing Note",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
async def gdrive_append_note(params: AppendNoteInput) -> str:
    """Append text to the end of an existing note without overwriting it.

    Reads current content, appends the new text with a separator, and saves.

    Args:
        params (AppendNoteInput): file_id or file_name, content, separator.

    Returns:
        str: JSON with file ID, name, and new total character count.
    """
    try:
        service = get_drive_service()

        if not params.file_id and not params.file_name:
            return "Error: Provide either file_id or file_name."

        file_id = params.file_id
        file_meta = None

        if not file_id:
            folder_id = _resolve_folder_id(params.folder_id)
            escaped = params.file_name.replace("'", "\\'")
            q = f"name = '{escaped}' and '{folder_id}' in parents and trashed = false"
            results = (
                service.files()
                .list(q=q, fields="files(id,name,mimeType)", pageSize=5)
                .execute()
            )
            files = results.get("files", [])
            if not files:
                return f"Error: File '{params.file_name}' not found."
            file_meta = files[0]
            file_id = file_meta["id"]

        if not file_meta:
            file_meta = (
                service.files()
                .get(fileId=file_id, fields="id,name,mimeType")
                .execute()
            )

        existing = _read_file_content(service, file_id, file_meta.get("mimeType", "text/plain"))
        new_content = existing + params.separator + params.content

        mime_type = file_meta.get("mimeType", "text/markdown")
        media = MediaInMemoryUpload(
            new_content.encode("utf-8"), mimetype=mime_type, resumable=False
        )
        updated = (
            service.files()
            .update(fileId=file_id, media_body=media, fields="id,name,modifiedTime")
            .execute()
        )

        return json.dumps(
            {
                "action": "appended",
                "id": updated["id"],
                "name": updated.get("name"),
                "modifiedTime": updated.get("modifiedTime"),
                "total_chars": len(new_content),
            },
            indent=2,
        )
    except Exception as e:
        return _handle_drive_error(e)


@mcp.tool(
    name="gdrive_search_notes",
    annotations={
        "title": "Search Notes in Google Drive",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def gdrive_search_notes(params: SearchNotesInput) -> str:
    """Full-text search across notes in the Google Drive folder.

    Uses Drive's fullText index to find files containing the query string.

    Args:
        params (SearchNotesInput): query string, optional folder_id, limit.

    Returns:
        str: JSON list of matching files with metadata.
    """
    try:
        service = get_drive_service()
        folder_id = _resolve_folder_id(params.folder_id)

        escaped_q = params.query.replace("'", "\\'")
        q = (
            f"fullText contains '{escaped_q}' "
            f"and '{folder_id}' in parents "
            f"and trashed = false"
        )
        results = (
            service.files()
            .list(
                q=q,
                fields="files(id,name,mimeType,modifiedTime,size)",
                pageSize=params.limit,
                orderBy="modifiedTime desc",
            )
            .execute()
        )
        files = [_format_file_entry(f) for f in results.get("files", [])]

        return json.dumps(
            {"query": params.query, "total": len(files), "files": files}, indent=2
        )
    except Exception as e:
        return _handle_drive_error(e)


@mcp.tool(
    name="gdrive_delete_note",
    annotations={
        "title": "Delete or Trash a Note",
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
async def gdrive_delete_note(params: DeleteNoteInput) -> str:
    """Move a note to trash (or permanently delete) in Google Drive.

    Defaults to trash_only=True for safety. Set trash_only=False to permanently
    delete (irreversible).

    Args:
        params (DeleteNoteInput): file_id or file_name, folder_id, trash_only.

    Returns:
        str: JSON confirmation with file ID and action taken.
    """
    try:
        service = get_drive_service()

        if not params.file_id and not params.file_name:
            return "Error: Provide either file_id or file_name."

        file_id = params.file_id
        file_name = params.file_name

        if not file_id:
            folder_id = _resolve_folder_id(params.folder_id)
            escaped = file_name.replace("'", "\\'")
            q = f"name = '{escaped}' and '{folder_id}' in parents and trashed = false"
            results = (
                service.files()
                .list(q=q, fields="files(id,name)", pageSize=5)
                .execute()
            )
            files = results.get("files", [])
            if not files:
                return f"Error: File '{file_name}' not found."
            file_id = files[0]["id"]
            file_name = files[0]["name"]

        if params.trash_only:
            service.files().update(fileId=file_id, body={"trashed": True}).execute()
            action = "trashed"
        else:
            service.files().delete(fileId=file_id).execute()
            action = "permanently_deleted"

        return json.dumps({"action": action, "id": file_id, "name": file_name}, indent=2)
    except Exception as e:
        return _handle_drive_error(e)


@mcp.tool(
    name="gdrive_create_folder",
    annotations={
        "title": "Create a Sub-folder in the Notes Folder",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
async def gdrive_create_folder(params: CreateFolderInput) -> str:
    """Create a new sub-folder inside the notes folder.

    Args:
        params (CreateFolderInput): folder_name, parent_folder_id.

    Returns:
        str: JSON with the new folder's ID and name.
    """
    try:
        service = get_drive_service()
        parent_id = _resolve_folder_id(params.parent_folder_id)

        file_meta = {
            "name": params.folder_name,
            "mimeType": "application/vnd.google-apps.folder",
            "parents": [parent_id],
        }
        folder = (
            service.files()
            .create(body=file_meta, fields="id,name,modifiedTime")
            .execute()
        )

        return json.dumps(
            {
                "action": "created_folder",
                "id": folder["id"],
                "name": folder.get("name"),
                "parent_id": parent_id,
            },
            indent=2,
        )
    except Exception as e:
        return _handle_drive_error(e)
