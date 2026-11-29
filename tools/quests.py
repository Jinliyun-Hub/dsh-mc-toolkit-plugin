#!/usr/bin/env python3
"""Best-effort FTB quest book checker.

Parses SNBT when it can and falls back to structural/regex checks when it
cannot, always saying which mode it used. It never edits the quest book.

Subcommands:
  check  inspect a quest book directory and report broken chains, duplicate
         ids, unknown item references and reward budgets
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

QUEST_ID_PATTERN = re.compile(r"\b[0-9A-Fa-f]{16}\b")
BARE_KEY_PATTERN = re.compile(r"[A-Za-z0-9_.+-]+")
NUMBER_PATTERN = re.compile(r"[-+]?\d+(?:\.\d+)?[bBsSlLfFdD]?")
TYPE_PREFIXES = {"B", "I", "L"}


class SnbtError(Exception):
    """Raised when the input cannot be parsed as SNBT."""


class Parser:
    def __init__(self, text: str) -> None:
        self.text = text
        self.pos = 0

    def error(self, message: str) -> SnbtError:
        return SnbtError(f"{message}（位置 {self.pos}）")

    def skip(self) -> None:
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char in " \t\r\n":
                self.pos += 1
            elif self.text.startswith("//", self.pos):
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end + 1
            else:
                return

    def peek(self) -> str:
        return self.text[self.pos] if self.pos < len(self.text) else ""

    def parse(self) -> object:
        self.skip()
        value = self.value()
        self.skip()
        if self.pos < len(self.text):
            raise self.error("解析结束后仍有剩余内容")
        return value

    def value(self) -> object:
        self.skip()
        char = self.peek()
        if char == "{":
            return self.mapping()
        if char == "[":
            return self.sequence()
        if char in "\"'":
            return self.string()
        return self.scalar()

    def mapping(self) -> dict:
        self.pos += 1
        result: dict = {}
        while True:
            self.skip()
            if self.peek() == "}":
                self.pos += 1
                return result
            if self.peek() == "":
                raise self.error("对象没有闭合")
            key = self.key()
            self.skip()
            if self.peek() != ":":
                raise self.error("键后缺少冒号")
            self.pos += 1
            result[str(key)] = self.value()
            self.skip()
            if self.peek() == ",":
                self.pos += 1
            elif self.peek() == "}":
                self.pos += 1
                return result
            elif self.peek() == "":
                raise self.error("对象没有闭合")

    def sequence(self) -> list:
        self.pos += 1
        self.skip()
        if self.peek() in TYPE_PREFIXES and self.text.startswith(";", self.pos + 1):
            self.pos += 2
        result: list = []
        while True:
            self.skip()
            if self.peek() == "]":
                self.pos += 1
                return result
            if self.peek() == "":
                raise self.error("数组没有闭合")
            result.append(self.value())
            self.skip()
            if self.peek() == ",":
                self.pos += 1
            elif self.peek() == "]":
                self.pos += 1
                return result
            elif self.peek() == "":
                raise self.error("数组没有闭合")

    def key(self) -> str:
        char = self.peek()
        if char in "\"'":
            return str(self.string())
        match = BARE_KEY_PATTERN.match(self.text, self.pos)
        if not match:
            raise self.error("无法识别的键")
        self.pos = match.end()
        return match.group(0)

    def string(self) -> str:
        quote = self.text[self.pos]
        self.pos += 1
        chunks: list[str] = []
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == "\\" and self.pos + 1 < len(self.text):
                chunks.append(self.text[self.pos + 1])
                self.pos += 2
                continue
            if char == quote:
                self.pos += 1
                return "".join(chunks)
            chunks.append(char)
            self.pos += 1
        raise self.error("字符串没有闭合")

    def scalar(self) -> object:
        match = NUMBER_PATTERN.match(self.text, self.pos)
        if match:
            raw = match.group(0)
            self.pos = match.end()
            body = raw[:-1] if raw[-1:].isalpha() else raw
            try:
                return float(body) if "." in body else int(body)
            except ValueError:
                return raw
        token = BARE_KEY_PATTERN.match(self.text, self.pos)
        if not token:
            raise self.error("无法识别的值")
        self.pos = token.end()
        raw = token.group(0)
        if raw in {"true", "false"}:
            return raw == "true"
        return raw


def parse_snbt(text: str) -> object:
    return Parser(text).parse()


def load_item_ids(path: Path | None) -> set[str]:
    if path is None or not path.is_file():
        return set()
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return set()
    items: set[str] = set()
    if isinstance(data, list):
        for entry in data:
            if isinstance(entry, dict) and isinstance(entry.get("id"), str):
                items.add(entry["id"])
    elif isinstance(data, dict):
        for key, value in data.items():
            if isinstance(key, str) and ":" in key:
                items.add(key)
            if isinstance(value, dict) and isinstance(value.get("id"), str):
                items.add(value["id"])
            if isinstance(value, list):
                for entry in value:
                    if isinstance(entry, dict) and isinstance(entry.get("id"), str):
                        items.add(entry["id"])
    return items


def item_references(task: dict) -> list[str]:
    refs: list[str] = []
    for key in ("item", "tag"):
        value = task.get(key)
        if isinstance(value, str):
            refs.append(value)
        elif isinstance(value, dict) and isinstance(value.get("id"), str):
            refs.append(value["id"])
    return [ref for ref in refs if ":" in ref]


def quest_id(value: object) -> str | None:
    if isinstance(value, str) and QUEST_ID_PATTERN.fullmatch(value.strip()):
        return value.strip().upper()
    return None


def check_document(document: object, source: str, report: dict, max_rewards: int, known_items: set[str]) -> None:
    if not isinstance(document, dict):
        report["warnings"].append(f"{source}：顶层不是对象，跳过。")
        return
    quests = document.get("quests")
    if not isinstance(quests, list):
        return
    report["quests"] += len(quests)
    local_ids: set[str] = set()
    for entry in quests:
        if not isinstance(entry, dict):
            continue
        quest = quest_id(entry.get("id"))
        if quest is None:
            report["warnings"].append(f"{source}：有任务缺少合法 16 位 id。")
            continue
        if quest in local_ids:
            report["errors"].append(f"{source}：任务 id 重复 {quest}")
        local_ids.add(quest)
        report["ids"].add(quest)
        dependencies = entry.get("dependencies")
        if isinstance(dependencies, list):
            for dep in dependencies:
                dep_id = quest_id(dep)
                if dep_id:
                    report["edges"].append((quest, dep_id, source))
                else:
                    report["warnings"].append(f"{source}：任务 {quest} 的前置不是合法 id：{dep!r}")
        rewards = entry.get("rewards")
        if isinstance(rewards, list) and len(rewards) > max_rewards:
            report["warnings"].append(f"{source}：任务 {quest} 有 {len(rewards)} 个奖励，超过预算 {max_rewards}")
        tasks = entry.get("tasks")
        if isinstance(tasks, list):
            if not tasks:
                report["warnings"].append(f"{source}：任务 {quest} 没有 task，可能永远不可完成")
            for task in tasks:
                if isinstance(task, dict):
                    for ref in item_references(task):
                        report["item_refs"].add((ref, source, quest))


def fallback_scan(text: str, source: str, report: dict) -> None:
    ids = [match.group(0).upper() for match in QUEST_ID_PATTERN.finditer(text)]
    report["ids"].update(ids)
    report["quests"] += max(0, text.count("quests:") - 1) if "quests:" in text else 0
    duplicates = {value for value in ids if ids.count(value) > 1}
    for value in sorted(duplicates):
        report["errors"].append(f"{source}：任务 id 重复 {value}")
    if text.count("{") != text.count("}"):
        report["warnings"].append(f"{source}：花括号不配对，文件可能被截断。")


def walk(root: Path, max_rewards: int, known_items: set[str], report: dict) -> list[Path]:
    files = sorted(path for path in root.rglob("*.snbt") if path.is_file())
    if not files:
        report["errors"].append(f"{root} 下没有 .snbt 文件。")
        return files
    for path in files:
        relative = path.relative_to(root).as_posix()
        try:
            text = path.read_text(encoding="utf-8-sig")
        except OSError as error:
            report["warnings"].append(f"{relative}：读不了（{error}）")
            continue
        try:
            document = parse_snbt(text)
        except SnbtError as error:
            report["unparsed"].append(relative)
            fallback_scan(text, relative, report)
            report["warnings"].append(f"{relative}：SNBT 未完全解析（{error}），已退回结构/正则检查。")
            continue
        check_document(document, relative, report, max_rewards, known_items)
    return files


def cycles(edges: list[tuple[str, str, str]]) -> list[list[str]]:
    graph: dict[str, list[str]] = {}
    for source, target, _ in edges:
        graph.setdefault(source, []).append(target)
    found: set[tuple[str, ...]] = set()
    for start in graph:
        stack: list[tuple[str, list[str]]] = [(start, [start])]
        while stack:
            node, path = stack.pop()
            for neighbour in graph.get(node, []):
                if neighbour == start:
                    found.add(tuple(sorted(path)))
                elif neighbour not in path and len(path) < 64:
                    stack.append((neighbour, path + [neighbour]))
    return [list(item) for item in sorted(found)]


def build_report(root: Path, max_rewards: int, items_path: Path | None) -> dict:
    report = {
        "root": str(root),
        "quests": 0,
        "ids": set(),
        "edges": [],
        "item_refs": set(),
        "errors": [],
        "warnings": [],
        "unparsed": [],
        "files": [],
    }
    known_items = load_item_ids(items_path)
    files = walk(root, max_rewards, known_items, report)
    report["files"] = [path.relative_to(root).as_posix() for path in files]
    ids = report["ids"]
    for source, target, origin in report["edges"]:
        if target not in ids:
            report["errors"].append(f"{origin}：任务 {source} 的前置 {target} 不存在（断链）")
    for loop in cycles(report["edges"]):
        report["errors"].append("前置成环：" + " → ".join(loop))
    if known_items:
        for ref, origin, quest in sorted(report["item_refs"]):
            if ref not in known_items:
                report["warnings"].append(f"{origin}：任务 {quest} 引用的 {ref} 不在 items.json")
    report["mode"] = "partial" if report["unparsed"] else "full"
    return report


def print_report(report: dict) -> None:
    print(f"目录：{report['root']}")
    print(f"文件：{len(report['files'])}  SNBT 条目：{'已解析' if report['mode'] == 'full' else '部分未解析'}")
    print(f"任务数（尽力统计）：{report['quests']}  id 数：{len(report['ids'])}  前置边：{len(report['edges'])}")
    if report["unparsed"]:
        print("未完全解析：" + "、".join(report["unparsed"]))
    if report["errors"]:
        print(f"错误 {len(report['errors'])} 条：")
        for line in report["errors"][:20]:
            print(f"- {line}")
    if report["warnings"]:
        print(f"警告 {len(report['warnings'])} 条：")
        for line in report["warnings"][:20]:
            print(f"- {line}")
    if not report["errors"] and not report["warnings"]:
        print("未发现问题。")


def write_markdown(report: dict, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    lines = [
        "# FTB 任务书校验",
        "",
        f"- 时间：{stamp}",
        f"- 目录：{report['root']}",
        f"- 模式：{'完全解析' if report['mode'] == 'full' else '部分未解析（已退回结构/正则检查）'}",
        f"- 文件：{len(report['files'])}",
        f"- 任务：{report['quests']}，id：{len(report['ids'])}，前置边：{len(report['edges'])}",
        "",
        "## 错误",
        "",
    ]
    lines += [f"- {line}" for line in report["errors"]] or ["- （无）"]
    lines += ["", "## 警告", ""]
    lines += [f"- {line}" for line in report["warnings"]] or ["- （无）"]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def cmd_check(args: argparse.Namespace) -> int:
    root = Path(args.path)
    if not root.is_dir():
        print(f"错误：目录不存在：{root}", file=sys.stderr)
        return 1
    report = build_report(root, args.max_rewards, Path(args.items) if args.items else None)
    if args.out:
        write_markdown(report, Path(args.out))
    if args.json:
        payload = {
            "root": report["root"],
            "mode": report["mode"],
            "files": len(report["files"]),
            "quests": report["quests"],
            "ids": len(report["ids"]),
            "edges": len(report["edges"]),
            "errors": report["errors"],
            "warnings": report["warnings"],
            "unparsed": report["unparsed"],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print_report(report)
    return 1 if report["errors"] else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="FTB 任务书尽力校验：check。")
    parser.add_argument("--json", action="store_true", help="输出 JSON。")
    subparsers = parser.add_subparsers(dest="command", required=True)
    check = subparsers.add_parser("check", help="校验任务书目录（config/ftbquests 或更高层）。")
    check.add_argument("path", help="任务书目录。")
    check.add_argument("--items", help="items.json，用于核对物品/方块 ID。")
    check.add_argument("--max-rewards", type=int, default=4, help="单任务奖励上限，默认 4。")
    check.add_argument("--out", help="Markdown 报告输出路径。")
    check.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="输出 JSON。")
    check.set_defaults(func=cmd_check)
    return parser


def configure_stdout() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8")
        except (ValueError, OSError):
            continue


def main() -> int:
    configure_stdout()
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
