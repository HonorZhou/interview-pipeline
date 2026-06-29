"""
Obsidian vault integration.

Writes structured interview notes and transcript files
to an Obsidian vault directory.
"""

import json
import shutil
from pathlib import Path
from typing import Optional
from datetime import datetime


def get_vault_path(config_path: Optional[str] = None) -> Path:
    """Resolve Obsidian vault path.

    Priority:
        1. Config file setting
        2. OBSIDIAN_VAULT_PATH env var
        3. Default: ~/Documents/Obsidian Vault
    """
    import os

    # Check env var first (fastest)
    env_path = os.environ.get("OBSIDIAN_VAULT_PATH", "")
    if env_path:
        return Path(env_path)

    # Try config
    if config_path:
        p = Path(config_path)
        if p.exists():
            return p

    # Default
    default = Path.home() / "Documents" / "Obsidian Vault"
    return default


def write_interview_note(
    content: str,
    company: str,
    role: str,
    date: str,
    vault_path: Optional[str] = None,
    output_dir: str = "",
) -> Path:
    """Write the analysis note to Obsidian vault.

    Args:
        content: Full markdown content of the analysis note.
        company: Company short name.
        role: Position title.
        date: Interview date (YYYY-MM-DD).
        vault_path: Path to Obsidian vault root.
        output_dir: Subdirectory within vault (e.g., "03-职业规划").

    Returns:
        Path to the created note file.
    """
    vault = Path(vault_path) if vault_path else get_vault_path()
    target_dir = vault / output_dir if output_dir else vault
    target_dir.mkdir(parents=True, exist_ok=True)

    safe_company = company.replace(" ", "").replace("/", "-")
    filename = f"面试记录-{safe_company}-{role}-{date}.md"
    note_path = target_dir / filename

    with open(note_path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"  Note saved: {note_path}")
    return note_path


def archive_transcripts(
    json_path: str,
    txt_path: str,
    meta_path: Optional[str] = None,
    company: str = "",
    date: str = "",
    vault_path: Optional[str] = None,
    output_dir: str = "",
) -> dict:
    """Copy transcript files to vault with interview-specific names.

    Args:
        json_path: Path to _transcript.json.
        txt_path: Path to _transcript.txt.
        meta_path: Path to _transcript_meta.json (optional).
        company: Company short name.
        date: Interview date.
        vault_path: Obsidian vault root.
        output_dir: Subdirectory within vault.

    Returns:
        dict mapping original -> archived paths.
    """
    vault = Path(vault_path) if vault_path else get_vault_path()
    target_dir = vault / output_dir if output_dir else vault
    target_dir.mkdir(parents=True, exist_ok=True)

    safe_company = company.replace(" ", "").replace("/", "-")
    result = {}

    # Archive JSON
    json_src = Path(json_path)
    json_dst = target_dir / f"面试音频-{safe_company}-{date}_transcript.json"
    shutil.copy2(json_src, json_dst)
    result["json"] = str(json_dst)
    print(f"  Transcript JSON: {json_dst.name}")

    # Archive TXT
    txt_src = Path(txt_path)
    txt_dst = target_dir / f"面试音频-{safe_company}-{date}_transcript.txt"
    shutil.copy2(txt_src, txt_dst)
    result["txt"] = str(txt_dst)
    print(f"  Transcript TXT: {txt_dst.name}")

    # Archive meta
    if meta_path:
        meta_src = Path(meta_path)
        meta_dst = target_dir / f"面试音频-{safe_company}-{date}_transcript_meta.json"
        shutil.copy2(meta_src, meta_dst)
        result["meta"] = str(meta_dst)

    return result


def archive_audio(
    audio_path: str,
    company: str,
    date: str,
    vault_path: Optional[str] = None,
    output_dir: str = "",
) -> Path:
    """Copy audio file to vault with interview-specific name.

    Returns:
        Path to archived audio file.
    """
    vault = Path(vault_path) if vault_path else get_vault_path()
    target_dir = vault / output_dir if output_dir else vault
    target_dir.mkdir(parents=True, exist_ok=True)

    safe_company = company.replace(" ", "").replace("/", "-")
    audio_src = Path(audio_path)
    audio_dst = target_dir / f"面试音频-{safe_company}-{date}.wav"

    shutil.copy2(audio_src, audio_dst)
    print(f"  Audio archived: {audio_dst.name}")
    return audio_dst
