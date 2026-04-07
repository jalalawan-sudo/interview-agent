"""Session logging and history management."""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SESSIONS_DIR = PROJECT_ROOT / "sessions"

_SAFE_FILENAME_RE = re.compile(r"[^a-zA-Z0-9_\-]")


def _sanitize(value: str) -> str:
    """Replace any non-alphanumeric/underscore/dash characters with underscores."""
    return _SAFE_FILENAME_RE.sub("_", value)


class SessionManager:
    """
    Saves and loads interview sessions as JSON files in sessions/.

    Security: filenames are sanitized; all paths are validated against
    SESSIONS_DIR before any read or write.
    """

    def __init__(self) -> None:
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)

    def save(self, mode: str, profile_name: str, messages: list[dict], context: dict) -> Path:
        """
        Persist an interview session to disk.

        Args:
            mode: Skill mode identifier (e.g. 'mock_interview').
            profile_name: Candidate's name, used in filename.
            messages: Full conversation message list.
            context: Extra context dict (role, company, etc.).

        Returns:
            Path to the saved JSON file.
        """
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        safe_mode = _sanitize(mode)
        filename = f"{timestamp}_{safe_mode}.json"

        # Validate that the resulting path stays inside SESSIONS_DIR
        target = SESSIONS_DIR / filename
        target.resolve().relative_to(SESSIONS_DIR.resolve())  # raises ValueError if outside

        payload = {
            "timestamp": datetime.now().isoformat(),
            "mode": mode,
            "profile_name": profile_name,
            "context": context,
            "messages": messages,
        }

        target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return target

    def load_recent(self, limit: int = 10) -> list[dict]:
        """
        Return metadata for the most recent sessions (newest first).

        Args:
            limit: Maximum number of sessions to return.

        Returns:
            List of dicts with keys: filename, timestamp, mode, profile_name, context.
        """
        sessions_dir = SESSIONS_DIR.resolve()
        results: list[dict] = []

        json_files = sorted(
            [f for f in sessions_dir.iterdir() if f.suffix == ".json" and f.is_file()],
            reverse=True,
        )

        for json_file in json_files[:limit]:
            # Security: confirm file is still inside SESSIONS_DIR
            try:
                json_file.resolve().relative_to(sessions_dir)
            except ValueError:
                continue

            try:
                data = json.loads(json_file.read_text(encoding="utf-8"))
                results.append(
                    {
                        "filename": json_file.name,
                        "timestamp": data.get("timestamp", "unknown"),
                        "mode": data.get("mode", "unknown"),
                        "profile_name": data.get("profile_name", "unknown"),
                        "context": data.get("context", {}),
                        "message_count": len(data.get("messages", [])),
                    }
                )
            except (json.JSONDecodeError, OSError):
                # Skip unreadable or malformed session files
                continue

        return results

    def load_full(self, filename: str) -> Optional[dict]:
        """
        Load the complete content of a single session file.

        Args:
            filename: Base filename only (no directory component).

        Returns:
            Parsed session dict, or None if not found / invalid.
        """
        safe_name = _sanitize(filename)
        target = (SESSIONS_DIR / safe_name).resolve()

        try:
            target.relative_to(SESSIONS_DIR.resolve())
        except ValueError:
            return None

        if not target.exists():
            return None

        try:
            return json.loads(target.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None
