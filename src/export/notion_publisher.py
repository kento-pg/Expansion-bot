"""
notion_publisher.py — Push Expansion Intelligence report to Notion.

Required env vars:
  NOTION_TOKEN
  NOTION_EXPANSION_PAGE_ID  — target page or database ID
"""
from __future__ import annotations

import os
import re
from datetime import datetime


def _rt(text: str) -> list[dict]:
    return [{"type": "text", "text": {"content": text[:2000]}}]


def _heading(text: str, level: int = 2) -> dict:
    t = {1: "heading_1", 2: "heading_2", 3: "heading_3"}.get(level, "heading_2")
    return {"object": "block", "type": t, t: {"rich_text": _rt(text)}}


def _paragraph(text: str) -> dict:
    return {"object": "block", "type": "paragraph",
            "paragraph": {"rich_text": _rt(text)}}


def _bullet(text: str) -> dict:
    return {"object": "block", "type": "bulleted_list_item",
            "bulleted_list_item": {"rich_text": _rt(text)}}


def _divider() -> dict:
    return {"object": "block", "type": "divider", "divider": {}}


def _callout(text: str, emoji: str = "🏢") -> dict:
    return {
        "object": "block", "type": "callout",
        "callout": {
            "rich_text": _rt(text),
            "icon": {"type": "emoji", "emoji": emoji},
        },
    }


def _strip_inline(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\*(.+?)\*",     r"\1", text)
    text = re.sub(r"`(.+?)`",       r"\1", text)
    text = re.sub(r"_(.+?)_",       r"\1", text)
    text = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", text)   # strip markdown links
    return text.strip()


def _parse_table(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        if re.match(r"^\|[-:\s|]+\|$", line):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        rows.append(cells)
    return rows


def _table_to_notion(rows: list[list[str]]) -> dict:
    if not rows:
        return _paragraph("")
    width = max(len(r) for r in rows)
    children = []
    for row in rows:
        cells = row + [""] * (width - len(row))
        children.append({
            "type": "table_row",
            "table_row": {"cells": [[{"type": "text", "text": {"content": c[:500]}}] for c in cells]},
        })
    return {
        "object": "block", "type": "table",
        "table": {
            "table_width": width,
            "has_column_header": True,
            "has_row_header": False,
            "children": children,
        },
    }


def markdown_to_blocks(markdown: str) -> list[dict]:
    blocks: list[dict] = []
    lines = markdown.splitlines()
    i = 0
    while i < len(lines):
        raw  = lines[i]
        line = raw.strip()
        if not line:
            i += 1; continue

        if line.startswith("### "):
            blocks.append(_heading(_strip_inline(line[4:]), 3)); i += 1
        elif line.startswith("## "):
            blocks.append(_heading(_strip_inline(line[3:]), 2)); i += 1
        elif line.startswith("# "):
            i += 1  # title used as page title
        elif line == "---":
            blocks.append(_divider()); i += 1
        elif line.startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip()); i += 1
            rows = _parse_table(table_lines)
            if rows:
                blocks.append(_table_to_notion(rows))
        elif line.startswith("_") and line.endswith("_"):
            blocks.append(_callout(_strip_inline(line), "📊")); i += 1
        elif re.match(r"^\s{2,}-\s", raw):
            blocks.append(_bullet(_strip_inline(raw.lstrip(" -")))); i += 1
        elif line.startswith("- "):
            blocks.append(_bullet(_strip_inline(line[2:]))); i += 1
        else:
            blocks.append(_paragraph(_strip_inline(line))); i += 1

    return blocks


def _append_blocks(notion, page_id: str, blocks: list[dict]) -> None:
    for start in range(0, len(blocks), 99):
        notion.blocks.children.append(block_id=page_id, children=blocks[start:start + 99])


def publish_to_notion(report_path: str, ts: datetime | None = None) -> str | None:
    token     = os.getenv("NOTION_TOKEN", "").strip()
    parent_id = os.getenv("NOTION_EXPANSION_PAGE_ID", "").strip()

    if not token or not parent_id:
        print("[Notion-Expansion] NOTION_TOKEN or NOTION_EXPANSION_PAGE_ID not set — skipping.")
        return None

    try:
        from notion_client import Client
        from notion_client.errors import APIResponseError
    except ImportError:
        print("[Notion-Expansion] notion-client not installed — run: pip install notion-client")
        return None

    from datetime import timedelta, timezone
    ts    = ts or datetime.now(timezone(timedelta(hours=7)))
    ts_wib = ts.astimezone(timezone(timedelta(hours=7)))
    title  = f"Expansion Report — {ts_wib.strftime('%Y-%m-%d %H:%M')} WIB"

    try:
        with open(report_path, encoding="utf-8") as f:
            markdown = f.read()
    except Exception as e:
        print(f"[Notion-Expansion] Cannot read report: {e}")
        return None

    notion = Client(auth=token)
    blocks = markdown_to_blocks(markdown)
    BATCH  = 99

    # Try database first, fall back to page
    try:
        from notion_client.errors import APIResponseError
        db_meta    = notion.databases.retrieve(database_id=parent_id)
        db_props   = db_meta.get("properties", {})
        properties = {"Name": {"title": [{"text": {"content": title}}]}}
        if db_props.get("Date", {}).get("type") == "date":
            properties["Date"] = {"date": {"start": ts_wib.strftime("%Y-%m-%d")}}

        response = notion.pages.create(
            parent={"database_id": parent_id},
            properties=properties,
            children=blocks[:BATCH],
        )
        page_id  = response["id"]
        page_url = response.get("url", "")
        if len(blocks) > BATCH:
            _append_blocks(notion, page_id, blocks[BATCH:])
        print(f"[Notion-Expansion] Published (database) → {page_url}")
        return page_url

    except Exception:
        pass

    try:
        response = notion.pages.create(
            parent={"page_id": parent_id},
            properties={"title": [{"text": {"content": title}}]},
            children=blocks[:BATCH],
        )
        page_id  = response["id"]
        page_url = response.get("url", "")
        if len(blocks) > BATCH:
            _append_blocks(notion, page_id, blocks[BATCH:])
        print(f"[Notion-Expansion] Published (subpage) → {page_url}")
        return page_url

    except Exception as e:
        print(f"[Notion-Expansion] Error: {e}")
        return None
