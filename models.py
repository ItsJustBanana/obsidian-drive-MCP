"""
Pydantic input models for all MCP tools.
"""

from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class ListNotesInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    folder_id: Optional[str] = Field(
        default=None,
        description="Google Drive folder ID to list. Defaults to GDRIVE_FOLDER_ID env var.",
    )
    query: Optional[str] = Field(
        default=None,
        description="Optional substring to filter file names (case-insensitive).",
        max_length=200,
    )
    include_subfolders: bool = Field(
        default=False,
        description="If True, recursively list files in sub-folders too.",
    )
    limit: int = Field(default=50, ge=1, le=500, description="Max files to return.")


class ReadNoteInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    file_id: Optional[str] = Field(
        default=None,
        description="Google Drive file ID. Provide this OR file_name.",
    )
    file_name: Optional[str] = Field(
        default=None,
        description="Exact file name (e.g. 'My Note.md'). Used to look up the file ID if file_id is not given.",
        max_length=500,
    )
    folder_id: Optional[str] = Field(
        default=None,
        description="Folder to search when using file_name lookup. Defaults to GDRIVE_FOLDER_ID.",
    )


class WriteNoteInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    file_name: str = Field(
        ...,
        description="File name including extension, e.g. 'My Note.md'.",
        min_length=1,
        max_length=500,
    )
    content: str = Field(..., description="Full text content to write to the file.")
    folder_id: Optional[str] = Field(
        default=None,
        description="Destination folder ID. Defaults to GDRIVE_FOLDER_ID env var.",
    )
    overwrite: bool = Field(
        default=True,
        description="If True and a file with the same name exists, overwrite it. If False, create a new file.",
    )


class AppendNoteInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    file_id: Optional[str] = Field(default=None, description="Drive file ID.")
    file_name: Optional[str] = Field(
        default=None, description="File name to look up if file_id is not given.", max_length=500
    )
    content: str = Field(..., description="Text to append to the end of the file.")
    folder_id: Optional[str] = Field(default=None, description="Folder for name lookup.")
    separator: str = Field(
        default="\n\n",
        description="String inserted between existing content and appended text.",
        max_length=10,
    )


class SearchNotesInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    query: str = Field(
        ...,
        description="Full-text search query. Searches within file content via Drive's fullText search.",
        min_length=1,
        max_length=500,
    )
    folder_id: Optional[str] = Field(default=None, description="Restrict search to this folder.")
    limit: int = Field(default=20, ge=1, le=100, description="Max results to return.")


class DeleteNoteInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    file_id: Optional[str] = Field(default=None, description="Drive file ID to delete.")
    file_name: Optional[str] = Field(
        default=None, description="File name to look up and delete.", max_length=500
    )
    folder_id: Optional[str] = Field(default=None, description="Folder for name lookup.")
    trash_only: bool = Field(
        default=True,
        description="If True (default), move to trash instead of permanently deleting.",
    )


class CreateFolderInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    folder_name: str = Field(
        ..., description="Name of the new folder.", min_length=1, max_length=500
    )
    parent_folder_id: Optional[str] = Field(
        default=None, description="Parent folder ID. Defaults to GDRIVE_FOLDER_ID."
    )
