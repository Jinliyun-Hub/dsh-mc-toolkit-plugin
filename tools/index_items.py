#!/usr/bin/env python3
"""Build a local item index from a mods directory.

Scans each jar for mod metadata, language files, item/block models, and
recipes, then writes one JSON file keyed by item id. This is a best-effort
index for cross-checking; MC 百科 / Minecraft Wiki remain authoritative.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import tomllib
except ImportError:  # pragma: no cover - Python < 3.11
    tomllib = None

LANG_RE = re.compile(r"^assets/([^/]+)/lang/([^/]+)\.json$")
ITEM_KEY_RE = re.compile(r"^(item|block|tile)\.([a-z0-9_.-]+)\.(.+?)(?:\.name)?$")
RECIPE_DIRS = ("recipes", "recipe")


class IndexError_(Exception):
    pass


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def read_json_bytes(raw: bytes) -> Any:
    return json.loads(raw.decode("utf-8-sig"))


def read_json_entry(archive: zipfile.ZipFile, name: str) -> Any:
    try:
        return read_json_bytes(archive.read(name))
    except (KeyError, UnicodeDecodeError, json.JSONDecodeError):
        return None


def parse_forge_metadata(archive: zipfile.ZipFile, name: str) -> list[dict]:
    raw = archive.read(name)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return []
    if tomllib is not None:
        try:
            data = tomllib.loads(text)
            mods = data.get("mods") or []
            if isinstance(mods, dict):
                mods = [mods]
            return [
                {
                    "id": str(mod.get("modId") or ""),
                    "name": str(mod.get("displayName") or mod.get("modId") or ""),
                    "version": str(mod.get("version") or ""),
                }
                for mod in mods
                if isinstance(mod, dict) and mod.get("modId")
            ]
        except Exception:
            pass
    match = re.search(r'modId\s*=\s*"([^"]+)"', text)
    if not match:
        return []
    name_match = re.search(r'displayName\s*=\s*"([^"]+)"', text)
    version_match = re.search(r'version\s*=\s*"([^"]+)"', text)
    return [{
        "id": match.group(1),
        "name": name_match.group(1) if name_match else match.group(1),
        "version": version_match.group(1) if version_match else "",
    }]


def read_mod_metadata(archive: zipfile.ZipFile) -> list[dict]:
    names = set(archive.namelist())
    mods: list[dict] = []
    for candidate in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
        if candidate in names:
            mods.extend(parse_forge_metadata(archive, candidate))
    if "fabric.mod.json" in names:
        data = read_json_entry(archive, "fabric.mod.json")
        if isinstance(data, dict) and data.get("id"):
            mods.append({
                "id": str(data.get("id")),
                "name": str(data.get("name") or data.get("id")),
                "version": str(data.get("version") or ""),
            })
    return mods


def read_lang_files(archive: zipfile.ZipFile) -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    for name in archive.namelist():
        match = LANG_RE.match(name)
        if not match:
            continue
        locale = match.group(2)
        data = read_json_entry(archive, name)
        if not isinstance(data, dict):
            continue
        bucket = result.setdefault(locale, {})
        for key, value in data.items():
            if isinstance(value, str):
                bucket[key] = value
    return result


def key_to_id(key: str) -> str | None:
    match = ITEM_KEY_RE.match(key)
    if not match:
        return None
    namespace = match.group(2).split(".")[0]
    path = match.group(3)
    if not namespace or not path:
        return None
    return f"{namespace}:{path}"


def discover_model_ids(archive: zipfile.ZipFile) -> set[str]:
    ids: set[str] = set()
    for name in archive.namelist():
        match = re.match(r"^assets/([^/]+)/models/item/(.+)\.json$", name)
        if match:
            ids.add(f"{match.group(1)}:{match.group(2)}")
            continue
        match = re.match(r"^assets/([^/]+)/blockstates/(.+)\.json$", name)
        if match:
            ids.add(f"{match.group(1)}:{match.group(2)}")
    return ids


def extract_item_ids(value: Any) -> list[str]:
    found: list[str] = []
    if isinstance(value, dict):
        for key in ("item", "id"):
            item = value.get(key)
            if isinstance(item, str):
                found.append(item)
        tag = value.get("tag")
        if isinstance(tag, str):
            found.append("#" + tag)
        for child in value.values():
            found.extend(extract_item_ids(child))
    elif isinstance(value, list):
        for child in value:
            found.extend(extract_item_ids(child))
    return found


def parse_recipe(data: dict) -> dict | None:
    result = data.get("result")
    result_id = None
    count = 1
    if isinstance(result, str):
        result_id = result
    elif isinstance(result, dict):
        for key in ("item", "id"):
            if isinstance(result.get(key), str):
                result_id = result[key]
                break
        try:
            count = int(result.get("count", 1))
        except (TypeError, ValueError):
            count = 1
    if not result_id:
        return None
    try:
        count = int(data.get("count", count))
    except (TypeError, ValueError):
        pass
    ingredients: list[str] = []
    for key in ("ingredients", "key", "ingredient", "base", "addition", "template"):
        if key in data:
            ingredients.extend(extract_item_ids(data[key]))
    deduped = []
    for item in ingredients:
        if item != result_id and item not in deduped:
            deduped.append(item)
    return {
        "type": str(data.get("type") or ""),
        "result": result_id,
        "count": count,
        "ingredients": deduped,
    }


def scan_recipes(archive: zipfile.ZipFile) -> dict[str, list[dict]]:
    recipes: dict[str, list[dict]] = {}
    for name in archive.namelist():
        parts = name.split("/")
        if len(parts) < 4 or parts[0] != "data" or parts[2] not in RECIPE_DIRS:
            continue
        if not name.endswith(".json"):
            continue
        data = read_json_entry(archive, name)
        if not isinstance(data, dict):
            continue
        parsed = parse_recipe(data)
        if not parsed:
            continue
        parsed["file"] = name
        recipes.setdefault(parsed["result"], []).append(parsed)
    return recipes


def scan_jar(path: Path) -> tuple[dict, list[dict], dict[str, list[dict]], set[str], dict[str, str], dict[str, str]]:
    try:
        archive = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as error:
        raise IndexError_(f"不是可读的 jar：{path}：{error}") from error
    with archive:
        mods = read_mod_metadata(archive)
        lang = read_lang_files(archive)
        en = lang.get("en_us", {})
        zh = lang.get("zh_cn", {})
        model_ids = discover_model_ids(archive)
        recipes = scan_recipes(archive)
        key_ids = {key_to_id(key) for key in set(en) | set(zh)}
        key_ids.discard(None)
        return mods, lang, recipes, model_ids, en, zh


def build_index(mods_dir: Path) -> dict:
    jars = sorted(mods_dir.glob("*.jar"))
    items: dict[str, dict] = {}
    warnings: list[str] = []
    for jar in jars:
        try:
            mods, _, recipes, model_ids, en, zh = scan_jar(jar)
        except IndexError_ as error:
            warnings.append(str(error))
            continue
        mod_by_namespace = {mod["id"]: mod for mod in mods}
        namespace_ids: set[str] = set(model_ids)
        for key in set(en) | set(zh):
            item_id = key_to_id(key)
            if item_id:
                namespace_ids.add(item_id)
        for item_id in namespace_ids:
            namespace, _, path = item_id.partition(":")
            if not path:
                continue
            entry = items.setdefault(item_id, {
                "id": item_id,
                "mod": namespace,
                "mod_name": mod_by_namespace.get(namespace, {}).get("name", namespace),
                "name_en": None,
                "name_zh": None,
                "recipes": [],
                "sources": [],
            })
            key_candidates = [f"item.{namespace}.{path}", f"block.{namespace}.{path}", f"tile.{namespace}.{path}.name"]
            if entry["name_en"] is None:
                entry["name_en"] = next((en[key] for key in key_candidates if key in en), None)
            if entry["name_zh"] is None:
                entry["name_zh"] = next((zh[key] for key in key_candidates if key in zh), None)
            if jar.name not in entry["sources"]:
                entry["sources"].append(jar.name)
            for recipe in recipes.get(item_id, []):
                if recipe not in entry["recipes"]:
                    entry["recipes"].append(recipe)
        for item_id, recipe_list in recipes.items():
            if item_id in items:
                continue
            namespace, _, path = item_id.partition(":")
            items[item_id] = {
                "id": item_id,
                "mod": namespace,
                "mod_name": mod_by_namespace.get(namespace, {}).get("name", namespace),
                "name_en": None,
                "name_zh": None,
                "recipes": recipe_list,
                "sources": [jar.name],
            }
        for recipe_list in recipes.values():
            for recipe in recipe_list:
                for ingredient in recipe.get("ingredients", []):
                    if ingredient.startswith("#"):
                        continue
                    namespace, _, path = ingredient.partition(":")
                    if namespace in mod_by_namespace and ingredient not in items:
                        items[ingredient] = {
                            "id": ingredient,
                            "mod": namespace,
                            "mod_name": mod_by_namespace.get(namespace, {}).get("name", namespace),
                            "name_en": None,
                            "name_zh": None,
                            "recipes": [],
                            "sources": [jar.name],
                        }
    for entry in items.values():
        entry["sources"].sort()
        entry["recipes"].sort(key=lambda item: item.get("file", ""))
    return {
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "modsDir": str(mods_dir),
        "jarCount": len(jars),
        "itemCount": len(items),
        "warnings": warnings,
        "items": dict(sorted(items.items())),
    }


def main() -> int:
    configure_stdout()
    parser = argparse.ArgumentParser(description="扫描 mods/*.jar 生成 items.json。")
    parser.add_argument("mods_dir", help="包含 jar 的 mods 目录。")
    parser.add_argument("--output", default="items.json", help="输出 JSON 路径，默认 items.json。")
    parser.add_argument("--indent", type=int, default=2, help="JSON 缩进，默认 2。")
    args = parser.parse_args()
    mods_dir = Path(args.mods_dir)
    if not mods_dir.is_dir():
        print(f"错误：目录不存在：{mods_dir}", file=sys.stderr)
        return 1
    index = build_index(mods_dir)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(index, ensure_ascii=False, indent=args.indent) + "\n",
        encoding="utf-8",
    )
    print(f"已生成：{output}")
    print(f"jar：{index['jarCount']}  物品：{index['itemCount']}  警告：{len(index['warnings'])}")
    missing_zh = sum(1 for item in index["items"].values() if item["name_zh"] is None)
    missing_en = sum(1 for item in index["items"].values() if item["name_en"] is None)
    print(f"缺英文名：{missing_en}  缺中文名：{missing_zh}")
    for warning in index["warnings"][:10]:
        print(f"警告：{warning}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
