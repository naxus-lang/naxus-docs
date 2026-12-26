"""Validate the issue register or archive completed entries and refresh the index."""
import argparse
from datetime import date
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1] / "issues"
OPEN = {"Open", "Investigating", "Confirmed", "In Progress", "Deferred"}
CLOSED = {"Resolved", "Rejected", "Duplicate"}
START = "<!-- active:start -->"
END = "<!-- active:end -->"


def register(root, sync=False):
    index = root / "README.md"
    original = index.read_text()
    if original.count(START) != 1 or original.count(END) != 1 or original.index(START) >= original.index(END):
        raise ValueError("課題索引の区切りを確認してください")
    seen, moves, rows = {}, [], []
    for group in ("active", "archive"):
        for path in sorted((root / group).rglob("*.md")):
            rel = path.relative_to(root).as_posix()
            match = re.fullmatch(r"(active|archive/\d{4})/([a-z]+)/([0-9]{4,})-[a-z0-9-]+\.md", rel)
            if not match or match[1].split("/")[0] != group:
                raise ValueError(f"{rel} 課題のパスが不正です")
            area, number = match[2], match[3]
            key = f"{area.upper()}-{number}"
            if key in seen:
                raise ValueError(f"{key} が重複しています {seen[key]} / {rel}")
            seen[key] = rel
            body = path.read_text()
            title = re.match(r"# " + key + r" ([^|\n]+)\n", body)
            if not title:
                raise ValueError(f"{rel} 見出しに {key} と件名が必要です")
            header = body.split("\n## ", 1)[0]
            fields = {}
            for name, value in re.findall(r"^\|([^|\n]+)\|([^|\n]*)\|$", header, re.M):
                name = name.strip()
                if name in fields:
                    raise ValueError(f"{rel} {name} が重複しています")
                fields[name] = value.strip()
            state = fields.get("状態")
            if state not in OPEN | CLOSED or fields.get("重要度") not in {"Critical", "High", "Medium", "Low"} or not fields.get("関連工程"):
                raise ValueError(f"{rel} 状態・重要度・関連工程を確認してください")
            if state in CLOSED:
                if not fields.get("終了根拠"):
                    raise ValueError(f"{rel} 終了根拠が必要です")
                year = str(date.fromisoformat(fields.get("終了日", "")).year)
                target = root / "archive" / year / area / path.name
                if group == "active":
                    if target.exists():
                        raise ValueError(f"{target} が既に存在します")
                    moves.append((path, target))
                elif path != target:
                    raise ValueError(f"{rel} 終了年が一致しません")
            elif group != "active" or fields.get("終了日") or fields.get("終了根拠"):
                raise ValueError(f"{rel} 未解決の課題は終了欄を空にして active に置きます")
            else:
                rows.append(f"| [{key}]({rel}) | {fields['重要度']} | {state} | {title[1]} | {fields['関連工程']} |")
    table = ["| ID | 重要度 | 状態 | 課題 | 関連工程 |", "|---|---|---|---|---|", *rows]
    updated = original.partition(START)[0] + START + "\n" + "\n".join(table) + "\n" + END + original.partition(END)[2]
    if not sync and (moves or updated != original):
        pending = ", ".join(p.name for p, _ in moves)
        raise ValueError(f"移動漏れまたは索引の差分 {pending}。python3 scripts/issues.py sync を実行してください")
    for source, dest in moves:
        dest.parent.mkdir(parents=True, exist_ok=True)
        source.rename(dest)
        print(f"{source} → {dest}")
    if updated != original:
        index.write_text(updated)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "sync"])
    try:
        register(ROOT, parser.parse_args().action == "sync")
    except (ValueError, OSError) as error:
        sys.exit(str(error))
