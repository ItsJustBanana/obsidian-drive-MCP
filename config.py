"""
Shared constants and environment configuration.
"""

import os

SCOPES = ["https://www.googleapis.com/auth/drive"]
TOKEN_FILE = os.path.join(os.path.dirname(__file__), "token.json")
CREDENTIALS_FILE = os.path.join(os.path.dirname(__file__), "credentials.json")
GDRIVE_FOLDER_ID = os.environ.get("GDRIVE_FOLDER_ID", "")

SUPPORTED_MIME_TYPES = {
    "text/plain": ".txt",
    "text/markdown": ".md",
    "application/vnd.google-apps.document": "gdoc",
}
