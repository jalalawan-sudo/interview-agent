"""Resume / profile loader supporting PDF, DOCX, Markdown, and plain text."""

import re
from pathlib import Path
from typing import Optional

# PROJECT_ROOT is the directory containing this file's parent (agent/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROFILE_DIR = PROJECT_ROOT / "profile"

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".md", ".txt"}
SKIP_FILENAMES = {"sample_profile.md", "README.md", "readme.md"}


class ProfileLoader:
    """
    Scans the profile/ directory and loads the first supported resume file.

    Security: all file access is restricted to PROFILE_DIR using pathlib.
    No user-supplied paths are used in file operations.
    """

    def load(self) -> Optional[dict]:
        """
        Find and parse the first supported resume file in profile/.

        Files named 'sample_profile.md' and 'README.md' are skipped so
        the bundled examples do not get loaded as a real profile.

        Returns:
            Dict with keys: name, raw_text, file_path, file_type.
            Returns None if no supported file is found.
        """
        if not PROFILE_DIR.is_dir():
            return None

        for candidate in sorted(PROFILE_DIR.iterdir()):
            # Security: resolve and confirm the file is inside PROFILE_DIR
            try:
                resolved = candidate.resolve()
                resolved.relative_to(PROFILE_DIR.resolve())
            except ValueError:
                # Path traversal attempt -- skip
                continue

            if not resolved.is_file():
                continue
            if resolved.name in SKIP_FILENAMES:
                continue
            if resolved.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue

            profile = self._parse(resolved)
            if profile:
                return profile

        return None

    def _parse(self, path: Path) -> Optional[dict]:
        """
        Parse a single resume file based on its extension.

        Args:
            path: Absolute Path to the file.

        Returns:
            Profile dict, or None if parsing fails.
        """
        ext = path.suffix.lower()
        try:
            if ext == ".pdf":
                return self._parse_pdf(path)
            elif ext == ".docx":
                return self._parse_docx(path)
            elif ext in {".md", ".txt"}:
                return self._parse_text(path)
        except Exception:
            # Skip corrupted or unreadable files and try the next one
            return None
        return None

    def _parse_pdf(self, path: Path) -> Optional[dict]:
        """Extract text from a PDF using pdfplumber."""
        import pdfplumber  # deferred import -- optional dependency

        text_parts: list[str] = []
        with pdfplumber.open(str(path)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)

        raw_text = "\n".join(text_parts).strip()
        if not raw_text:
            return None

        return {
            "name": self._extract_name(raw_text),
            "raw_text": raw_text,
            "file_path": str(path),
            "file_type": "pdf",
        }

    def _parse_docx(self, path: Path) -> Optional[dict]:
        """Extract text from a DOCX file using python-docx."""
        from docx import Document  # deferred import -- optional dependency

        doc = Document(str(path))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        raw_text = "\n".join(paragraphs).strip()
        if not raw_text:
            return None

        return {
            "name": self._extract_name(raw_text),
            "raw_text": raw_text,
            "file_path": str(path),
            "file_type": "docx",
        }

    def _parse_text(self, path: Path) -> Optional[dict]:
        """Read a Markdown or plain-text resume."""
        raw_text = path.read_text(encoding="utf-8", errors="replace").strip()
        if not raw_text:
            return None

        return {
            "name": self._extract_name(raw_text),
            "raw_text": raw_text,
            "file_path": str(path),
            "file_type": path.suffix.lstrip("."),
        }

    def _extract_name(self, text: str) -> str:
        """
        Heuristically extract a candidate name from the first non-empty line.

        Falls back to 'Candidate' if nothing looks like a name.
        """
        for line in text.splitlines():
            line = line.strip()
            # Strip Markdown heading markers
            line = re.sub(r"^#+\s*", "", line).strip()
            if not line:
                continue
            # Accept lines that look like a name: 2-5 words, mostly alphabetic
            words = line.split()
            if 2 <= len(words) <= 5 and all(re.match(r"[A-Za-z''\-\.]+$", w) for w in words):
                return line
        return "Candidate"
