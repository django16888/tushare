from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
from pathlib import Path
from typing import Iterable, Optional


def _default_transcripts_dir() -> Path:
    """
    Default Cursor agent transcripts location for this workspace on this machine.
    Falls back to ~/.cursor/projects/*/agent-transcripts if the exact folder isn't found.
    """
    home = Path.home()
    exact = home / ".cursor" / "projects" / "Users-yn-Documents-stocks-Tushare" / "agent-transcripts"
    if exact.exists():
        return exact

    root = home / ".cursor" / "projects"
    if root.exists():
        candidates = sorted(root.glob("*/agent-transcripts"))
        if candidates:
            return candidates[0]
    return exact


def _slugify(s: str) -> str:
    s = s.strip()
    if not s:
        return "chat"
    s = re.sub(r"\s+", "-", s)
    s = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff._-]+", "", s)
    return s[:80] or "chat"


def _iter_jsonl(path: Path) -> Iterable[dict]:
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)


def _extract_text_parts(message: dict) -> str:
    """
    Cursor transcript schema (observed):
    {"role": "...", "message": {"content": [{"type": "text", "text": "..."} , ...]}}
    """
    msg = message.get("message") or {}
    parts = msg.get("content") or []
    texts: list[str] = []
    for p in parts:
        if isinstance(p, dict) and p.get("type") == "text":
            t = p.get("text")
            if isinstance(t, str) and t.strip():
                texts.append(t)
    return "\n".join(texts).strip()


_FENCE_RE = re.compile(r"```[a-zA-Z0-9_-]*\n([\s\S]*?)\n```", re.MULTILINE)


def _extract_commands(text: str) -> list[str]:
    cmds: list[str] = []
    for block in _FENCE_RE.findall(text or ""):
        for raw in block.splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("$"):
                line = line[1:].strip()
            if re.match(r"^(python3?|pip3?|conda|mamba|uv|poetry|npm|pnpm|yarn|brew|apt|git|export)\b", line):
                cmds.append(line)
    # de-dup while keeping order
    seen: set[str] = set()
    out: list[str] = []
    for c in cmds:
        if c in seen:
            continue
        seen.add(c)
        out.append(c)
    return out


def _pick_latest_jsonl(transcripts_dir: Path) -> Path:
    files = list(transcripts_dir.glob("*/*.jsonl"))
    if not files:
        raise SystemExit(f"No transcript jsonl found under: {transcripts_dir}")
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0]


def _export(
    transcript: Path,
    out_dir: Path,
    title: str,
) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)

    parent_id = transcript.parent.name
    now = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    slug = _slugify(title)

    full_path = out_dir / f"{now}-{slug}-{parent_id}-full.md"
    cmd_path = out_dir / f"{now}-{slug}-{parent_id}-commands.md"

    all_cmds: list[str] = []

    lines: list[str] = []
    lines.append(f"## {title}")
    lines.append("")
    lines.append(f"- **exported_at**: {dt.datetime.now().isoformat(timespec='seconds')}")
    lines.append(f"- **transcript**: `{transcript}`")
    lines.append("")

    for rec in _iter_jsonl(transcript):
        role = rec.get("role", "unknown")
        text = _extract_text_parts(rec)
        if not text:
            continue

        lines.append(f"### {role}")
        lines.append("")
        lines.append(text)
        lines.append("")

        all_cmds.extend(_extract_commands(text))

    full_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

    cmd_lines: list[str] = []
    cmd_lines.append(f"## {title} - commands")
    cmd_lines.append("")
    cmd_lines.append(f"- **exported_at**: {dt.datetime.now().isoformat(timespec='seconds')}")
    cmd_lines.append(f"- **transcript**: `{transcript}`")
    cmd_lines.append("")
    if all_cmds:
        cmd_lines.append("```bash")
        cmd_lines.extend(all_cmds)
        cmd_lines.append("```")
        cmd_lines.append("")
    else:
        cmd_lines.append("_No commands found in fenced code blocks._")
        cmd_lines.append("")

    cmd_path.write_text("\n".join(cmd_lines).rstrip() + "\n", encoding="utf-8")
    return full_path, cmd_path


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Sync latest Cursor chat transcripts into docs/chat.")
    p.add_argument("--title", default="会话记录", help="Title used in exported markdown filename and heading.")
    p.add_argument("--transcripts-dir", default=None, help="Cursor agent-transcripts directory (optional).")
    p.add_argument("--transcript", default=None, help="Specific transcript .jsonl path (optional).")
    p.add_argument("--out-dir", default="docs/chat", help="Output directory. Default: docs/chat")
    return p.parse_args()


def main() -> None:
    args = _parse_args()

    out_dir = Path(args.out_dir)

    if args.transcript:
        transcript = Path(args.transcript).expanduser()
    else:
        tdir = Path(args.transcripts_dir).expanduser() if args.transcripts_dir else _default_transcripts_dir()
        transcript = _pick_latest_jsonl(tdir)

    full_path, cmd_path = _export(transcript=transcript, out_dir=out_dir, title=args.title)
    print(f"exported:\n- {full_path}\n- {cmd_path}")


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUTF8", "1")
    main()

