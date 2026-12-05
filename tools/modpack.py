#!/usr/bin/env python3
"""Small, dependency-free helper for Modrinth-based modpacks.

Subcommands:
  search   find projects on Modrinth
  resolve  pick a version for a project, filtered by target MC/loader
  verify   check local files against a modrinth.index.json (or .mrpack)
  pack     build a .mrpack / PCL instance zip / CurseForge zip from a source directory
  target   derive minecraft / loader / loaderVersion from launcher metadata
  scan     read mod metadata out of a pack, write mods.csv, report conflicts
  diff     compare two packs by modId

The script never edits target.json and never guesses a Minecraft version.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

try:  # Python 3.11+
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - older runtimes fall back to regex
    tomllib = None

API_BASE = os.environ.get("MODRINTH_API_BASE", "https://api.modrinth.com/v2").rstrip("/")
USER_AGENT = "dsh-mc-toolkit/1.0 (local modpack helper)"
DEFAULT_TIMEOUT = 30
HASH_ALGOS = ("sha512", "sha1")


class CliError(Exception):
    pass


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def http_json(url: str) -> dict:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=DEFAULT_TIMEOUT) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        body = error.read(500).decode("utf-8", "replace")
        if error.code == 429:
            raise CliError("Modrinth 限流（429），稍后再试，或减少请求量。") from error
        raise CliError(f"请求失败：HTTP {error.code} {url}\n{body}") from error
    except urllib.error.URLError as error:
        raise CliError(f"网络请求失败：{error.reason}") from error
    except TimeoutError as error:
        raise CliError(f"请求超时：{url}") from error


def load_target(args: argparse.Namespace) -> tuple[str | None, str | None]:
    mc = args.mc
    loader = args.loader
    if args.target:
        target_path = Path(args.target)
        try:
            target = json.loads(target_path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError) as error:
            raise CliError(f"读不了 target.json：{target_path}：{error}") from error
        mc = mc or target.get("minecraft")
        loader = loader or target.get("loader")
    if loader:
        loader = str(loader).lower().replace("-loader", "")
        if loader == "neo":
            loader = "neoforge"
    return mc, loader


def project_license(project: dict) -> str:
    license_info = project.get("license") or {}
    return license_info.get("id") or license_info.get("name") or "unknown"


def short(text: object, width: int = 60) -> str:
    value = " ".join(str(text or "").split())
    if len(value) <= width:
        return value
    return value[: width - 1] + "…"


def print_table(headers: list[str], rows: list[list[str]]) -> None:
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))
    print("  ".join(header.ljust(widths[index]) for index, header in enumerate(headers)))
    print("  ".join("-" * width for width in widths))
    for row in rows:
        print("  ".join(cell.ljust(widths[index]) for index, cell in enumerate(row)))


def cmd_search(args: argparse.Namespace) -> int:
    mc, loader = load_target(args)
    facets: list[list[str]] = [["project_type:mod"]]
    if mc:
        facets.append([f"versions:{mc}"])
    if loader:
        facets.append([f"categories:{loader}"])
    params = {
        "query": args.query,
        "limit": str(args.limit),
        "facets": json.dumps(facets, separators=(",", ":")),
    }
    data = http_json(f"{API_BASE}/search?{urllib.parse.urlencode(params)}")
    hits = data.get("hits") or []
    if args.json:
        print(json.dumps(hits, ensure_ascii=False, indent=2))
        return 0
    if not hits:
        print("没有找到匹配项目。")
        return 0
    rows = []
    for hit in hits:
        rows.append([
            str(hit.get("project_id", "")),
            str(hit.get("slug", "")),
            short(hit.get("title", ""), 36),
            str(hit.get("downloads", 0)),
            str(hit.get("license", "unknown")),
        ])
    print_table(["PROJECT ID", "SLUG", "TITLE", "DOWNLOADS", "LICENSE"], rows)
    print(f"\n共 {len(hits)} 个结果；用 resolve <slug> 查看具体版本。")
    return 0


def cmd_resolve(args: argparse.Namespace) -> int:
    mc, loader = load_target(args)
    project = http_json(f"{API_BASE}/project/{urllib.parse.quote(args.project, safe='')}")
    params: dict[str, str] = {}
    if mc:
        params["game_versions"] = json.dumps([mc])
    if loader:
        params["loaders"] = json.dumps([loader])
    query = f"?{urllib.parse.urlencode(params)}" if params else ""
    versions = http_json(
        f"{API_BASE}/project/{urllib.parse.quote(project['id'], safe='')}/version{query}"
    )
    versions = sorted(
        versions,
        key=lambda item: item.get("date_published", ""),
        reverse=True,
    )
    # Newest first, but stable-release builds before betas/alphas for the same target.
    versions.sort(key=lambda item: {"release": 0, "beta": 1, "alpha": 2}.get(item.get("version_type", ""), 3))
    if args.json:
        print(json.dumps({"project": project, "versions": versions}, ensure_ascii=False, indent=2))
        return 0
    print(f"项目：{project.get('title')} ({project.get('slug')})")
    print(f"许可证：{project_license(project)}")
    if mc or loader:
        print(f"筛选：MC={mc or '不限'}  加载器={loader or '不限'}")
    if not versions:
        print("\n没有匹配的版本；检查 target.json、MC 版本与加载器。")
        return 1
    for version in versions[: args.limit]:
        print(f"\n版本：{version.get('version_number')}  ({version.get('id')})")
        print(f"发布：{version.get('date_published', '')[:10]}  类型：{version.get('version_type', '')}")
        print(f"MC：{', '.join(version.get('game_versions') or [])}")
        print(f"加载器：{', '.join(version.get('loaders') or [])}")
        for file in version.get("files") or []:
            hashes = file.get("hashes") or {}
            print(f"  文件：{file.get('filename')}  {file.get('size', 0)} bytes")
            print(f"  下载：{file.get('url')}")
            for algo in HASH_ALGOS:
                if hashes.get(algo):
                    print(f"  {algo}：{hashes[algo]}")
        deps = version.get("dependencies") or []
        if deps:
            print("  依赖：")
            for dep in deps:
                print(
                    f"    - {dep.get('dependency_type', '?')} "
                    f"project={dep.get('project_id')} version={dep.get('version_id')}"
                )
    return 0


def manifest_from_path(path: Path) -> tuple[dict, Path]:
    if path.suffix.lower() in {".mrpack", ".zip"}:
        try:
            with zipfile.ZipFile(path) as archive:
                raw = archive.read("modrinth.index.json")
        except (OSError, KeyError, zipfile.BadZipFile) as error:
            raise CliError(f"读不了 .mrpack 里的 modrinth.index.json：{path}：{error}") from error
        try:
            return json.loads(raw.decode("utf-8")), path.parent
        except json.JSONDecodeError as error:
            raise CliError(f"modrinth.index.json 不是合法 JSON：{error}") from error
    try:
        return json.loads(path.read_text(encoding="utf-8-sig")), path.parent
    except (OSError, json.JSONDecodeError) as error:
        raise CliError(f"读不了清单：{path}：{error}") from error


def safe_relative(path_value: str) -> Path:
    path = Path(path_value.replace("\\", "/"))
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise CliError(f"清单路径不安全：{path_value!r}")
    return path


def file_hash(path: Path, algo: str) -> str:
    digest = hashlib.new(algo)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_file(url: str, destination: Path) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise CliError(f"拒绝非 http(s) 下载地址：{url}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            with destination.open("wb") as handle:
                shutil.copyfileobj(response, handle, length=1024 * 1024)
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as error:
        raise CliError(f"下载失败：{url}：{error}") from error


def cmd_verify(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    manifest, default_root = manifest_from_path(manifest_path)
    root = Path(args.root) if args.root else default_root
    files = manifest.get("files")
    if not isinstance(files, list):
        raise CliError("清单缺少 files 数组。")
    results: list[dict] = []
    failed = False
    for entry in files:
        if not isinstance(entry, dict):
            continue
        rel = safe_relative(str(entry.get("path", "")))
        local = root / rel
        hashes = entry.get("hashes") or {}
        chosen = next((algo for algo in HASH_ALGOS if hashes.get(algo)), None)
        status = "OK"
        expected = hashes.get(chosen, "") if chosen else ""
        actual = ""
        if not local.exists():
            if args.fetch:
                urls = entry.get("downloads") or []
                if not urls:
                    status = "NO-URL"
                else:
                    try:
                        download_file(str(urls[0]), local)
                    except CliError as error:
                        status = "FETCH-FAIL"
                        actual = str(error)
            else:
                status = "MISSING"
        if status == "OK" and not local.exists():
            status = "MISSING"
        if status == "OK" and not chosen:
            status = "NO-HASH"
        if status == "OK" and chosen:
            actual = file_hash(local, chosen)
            if actual.lower() != str(expected).lower():
                status = "MISMATCH"
        if status == "OK" and entry.get("size") is not None:
            if local.stat().st_size != int(entry["size"]):
                status = "SIZE"
        if status != "OK":
            failed = True
        results.append({
            "path": rel.as_posix(),
            "status": status,
            "expected": str(expected)[:16],
            "actual": str(actual)[:16],
        })
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        print_table(
            ["PATH", "STATUS", "EXPECTED", "ACTUAL"],
            [[item["path"], item["status"], item["expected"], item["actual"]] for item in results],
        )
    if failed:
        print("\n校验未通过：有缺失、哈希不符或大小不符的文件。", file=sys.stderr)
        return 1
    print(f"\n校验通过：{len(results)} 个文件。")
    return 0


def collect_pack_entries(source: Path) -> list[tuple[Path, str]]:
    entries: list[tuple[Path, str]] = []
    index = source / "modrinth.index.json"
    if not index.is_file():
        raise CliError(f"源目录缺少 modrinth.index.json：{source}")
    entries.append((index, "modrinth.index.json"))
    for prefix in ("overrides", "client-overrides", "server-overrides"):
        directory = source / prefix
        if not directory.is_dir():
            continue
        for path in sorted(directory.rglob("*")):
            if not path.is_file():
                continue
            if path.name in {".DS_Store", "Thumbs.db"}:
                continue
            arcname = path.relative_to(source).as_posix()
            entries.append((path, arcname))
    return entries


def validate_index(index: dict) -> None:
    if index.get("formatVersion") != 1:
        raise CliError("modrinth.index.json 的 formatVersion 必须是 1。")
    if index.get("game") != "minecraft":
        raise CliError("modrinth.index.json 的 game 必须是 minecraft。")
    for key in ("versionId", "name"):
        if not str(index.get(key, "")).strip():
            raise CliError(f"modrinth.index.json 缺少 {key}。")
    if not isinstance(index.get("files"), list):
        raise CliError("modrinth.index.json 缺少 files 数组。")
    for entry in index["files"]:
        if not isinstance(entry, dict):
            raise CliError("files 里存在非对象条目。")
        safe_relative(str(entry.get("path", "")))
        if not entry.get("downloads"):
            raise CliError(f"文件缺少 downloads：{entry.get('path')}")
        if not entry.get("hashes"):
            raise CliError(f"文件缺少 hashes：{entry.get('path')}")


def cmd_pack(args: argparse.Namespace) -> int:
    fmt = str(getattr(args, "format", "mrpack") or "mrpack").lower()
    if fmt not in {"mrpack", "pcl", "curseforge"}:
        raise CliError(f"未知格式：{fmt}（可选 mrpack / pcl / curseforge）")
    source = Path(args.source)
    output = Path(args.output)
    index_path = source / "modrinth.index.json"
    try:
        index = json.loads(index_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as error:
        raise CliError(f"读不了 modrinth.index.json：{error}") from error
    validate_index(index)
    entries = collect_pack_entries(source)
    if output.exists() and not args.force:
        raise CliError(f"输出已存在：{output}；加 --force 覆盖。")
    output.parent.mkdir(parents=True, exist_ok=True)
    generated: dict[str, str] = {}
    written: list[tuple[Path, str]] = []
    if fmt == "mrpack":
        written = entries
    elif fmt == "pcl":
        name = slugify(getattr(args, "name", None) or index.get("name") or index.get("versionId"))
        written = remap_overrides(entries, ".minecraft/")
        generated[f".minecraft/versions/{name}/{name}.json"] = (
            json.dumps(build_version_json(index, name), ensure_ascii=False, indent=2) + "\n"
        )
        print(f"PCL 实例 id：{name}（启动器里选它；mainClass 已按加载器写好）", file=sys.stderr)
    else:
        written = remap_overrides(entries, "overrides/")
        manifest = build_curseforge_manifest(index, args)
        generated["manifest.json"] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
        if not manifest["files"]:
            print(
                "警告：没有 curseforge.json，manifest.files 为空；这些 mod 只能手动安装或用 overrides/ 分发。",
                file=sys.stderr,
            )
    write_zip(output, written, generated)
    digest = file_hash(output, "sha256")
    if args.json:
        print(json.dumps({
            "output": str(output),
            "format": fmt,
            "size": output.stat().st_size,
            "sha256": digest,
            "entries": len(written) + len(generated),
        }, ensure_ascii=False, indent=2))
    else:
        print(f"已生成（{fmt}）：{output}")
        print(f"文件数：{len(written) + len(generated)}  大小：{output.stat().st_size} bytes")
        print(f"sha256：{digest}")
    jar_warning = [arc for _, arc in written if arc.lower().endswith(".jar") and arc.startswith("overrides/")]
    if jar_warning:
        print(
            "警告：overrides/ 里包含 jar，确认原 mod 许可证允许再分发，否则移出并改为手动安装。",
            file=sys.stderr,
        )
    return 0


# ---------------------------------------------------------------------------
# target: derive the version baseline from launcher metadata
# ---------------------------------------------------------------------------

LOADER_ARTIFACTS = (
    ("net.minecraftforge:forge", "forge"),
    ("net.neoforged:neoforge", "neoforge"),
    ("net.fabricmc:fabric-loader", "fabric"),
    ("org.quiltmc:quilt-loader", "quilt"),
)

BUILTIN_DEPENDENCIES = {
    "minecraft", "forge", "neoforge", "fabricloader", "fabric-loader",
    "quilt_loader", "quilt-loader", "java",
}

MC_VERSION_PATTERN = re.compile(r"\b(1\.\d+(?:\.\d+)?)\b")
JAR_FILE_PATTERN = re.compile(r"\.jar$", re.IGNORECASE)
NESTED_JAR_PATTERN = re.compile(r"^META-INF/(?:jarjar|jars)/.*\.jar$", re.IGNORECASE)


def read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as error:
        raise CliError(f"读不了 JSON：{path}：{error}") from error
    if not isinstance(data, dict):
        raise CliError(f"不是 JSON 对象：{path}")
    return data


def loader_from_artifact(name: str) -> tuple[str, str] | None:
    for prefix, loader in LOADER_ARTIFACTS:
        if name.startswith(prefix + ":"):
            version = name.split(":")[-1]
            if loader == "forge" and "-" in version:
                version = version.rsplit("-", 1)[1]
            return loader, version
    return None


def detect_from_version_json(data: dict) -> dict:
    result: dict = {"source": "启动器版本 JSON"}
    minecraft = None
    for key in ("inheritsFrom", "clientVersion", "jar"):
        value = data.get(key)
        if isinstance(value, str):
            found = MC_VERSION_PATTERN.search(value)
            if found:
                minecraft = found.group(1)
                break
    if minecraft is None and isinstance(data.get("id"), str):
        found = MC_VERSION_PATTERN.search(data["id"])
        minecraft = found.group(1) if found else None
    result["minecraft"] = minecraft
    for library in data.get("libraries") or []:
        if not isinstance(library, dict):
            continue
        found = loader_from_artifact(str(library.get("name", "")))
        if found:
            result["loader"], result["loaderVersion"] = found
            break
    return result


def detect_from_mmc_pack(data: dict) -> dict:
    result: dict = {"source": "Prism mmc-pack.json"}
    for component in data.get("components") or []:
        if not isinstance(component, dict):
            continue
        uid = str(component.get("uid", ""))
        version = component.get("version")
        if uid == "net.minecraft":
            result["minecraft"] = version
        elif uid == "net.minecraftforge":
            result["loader"], result["loaderVersion"] = "forge", version
        elif uid == "net.neoforged":
            result["loader"], result["loaderVersion"] = "neoforge", version
        elif uid == "net.fabricmc.fabric-loader":
            result["loader"], result["loaderVersion"] = "fabric", version
        elif uid == "org.quiltmc.quilt-loader":
            result["loader"], result["loaderVersion"] = "quilt", version
    return result


def detect_from_index(data: dict) -> dict:
    deps = data.get("dependencies")
    if not isinstance(deps, dict):
        deps = {}
    result: dict = {"source": "modrinth.index.json", "minecraft": deps.get("minecraft")}
    for key, loader in (
        ("forge", "forge"), ("neoforge", "neoforge"),
        ("fabric-loader", "fabric"), ("quilt-loader", "quilt"),
    ):
        if key in deps:
            result["loader"], result["loaderVersion"] = loader, deps[key]
            break
    return result


def detect_from_curseforge(data: dict) -> dict:
    mc = data.get("minecraft")
    if not isinstance(mc, dict):
        mc = {}
    result: dict = {"source": "CurseForge manifest.json", "minecraft": mc.get("version")}
    for entry in mc.get("modLoaders") or []:
        if not isinstance(entry, dict):
            continue
        raw = str(entry.get("id", ""))
        for loader in ("forge", "neoforge", "fabric", "quilt"):
            if raw.startswith(loader + "-"):
                result["loader"] = loader
                result["loaderVersion"] = raw[len(loader) + 1:]
                return result
    return result


def pack_format_from_meta(directory: Path) -> int | None:
    meta = directory / "pack.mcmeta"
    if not meta.is_file():
        return None
    try:
        data = json.loads(meta.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return None
    pack = data.get("pack") if isinstance(data, dict) else None
    if isinstance(pack, dict) and isinstance(pack.get("pack_format"), int):
        return pack["pack_format"]
    return None


def target_from_directory(directory: Path) -> dict:
    target_json = directory / "target.json"
    if target_json.is_file():
        data = read_json(target_json)
        return {
            "minecraft": data.get("minecraft"),
            "loader": data.get("loader"),
            "loaderVersion": data.get("loaderVersion"),
            "packFormat": data.get("packFormat"),
            "source": "target.json",
            "notes": [],
        }
    candidates: list[dict] = []
    for name, detector in (
        ("modrinth.index.json", detect_from_index),
        ("manifest.json", detect_from_curseforge),
        ("mmc-pack.json", detect_from_mmc_pack),
    ):
        path = directory / name
        if path.is_file():
            try:
                candidates.append(detector(read_json(path)))
            except CliError:
                continue
    version_jsons: list[Path] = []
    versions_dir = directory / "versions"
    if versions_dir.is_dir():
        version_jsons = sorted(versions_dir.glob("*/*.json"))[:8]
    if directory.parent.name == "versions" and list(directory.glob("*.json")):
        version_jsons = sorted(directory.glob("*.json"))[:8]
    for path in version_jsons:
        try:
            candidates.append(detect_from_version_json(read_json(path)))
        except CliError:
            continue
    config = directory / "PCL" / "config.json"
    notes: list[str] = []
    if config.is_file():
        notes.append("找到 PCL/config.json；它只用于参考，版本基线以版本 JSON/清单为准。")
    resolved: dict = {
        "minecraft": None, "loader": None, "loaderVersion": None,
        "packFormat": None, "source": None, "notes": notes,
    }
    sources: list[str] = []
    for candidate in candidates:
        sources.append(str(candidate.get("source")))
        if resolved["minecraft"] is None and candidate.get("minecraft"):
            resolved["minecraft"] = candidate["minecraft"]
            resolved["source"] = candidate["source"]
        if resolved["loader"] is None and candidate.get("loader"):
            resolved["loader"] = candidate["loader"]
            resolved["loaderVersion"] = candidate.get("loaderVersion")
    if not candidates:
        notes.append("没有找到 target.json、版本 JSON、modrinth.index.json、manifest.json 或 mmc-pack.json。")
    elif len(candidates) > 1:
        notes.append("来源：" + "、".join(sources) + "；以第一个含 MC 版本的来源为准。")
    pack_format = pack_format_from_meta(directory)
    if pack_format is not None:
        resolved["packFormat"] = pack_format
        notes.append("packFormat 取自 pack.mcmeta。")
    elif resolved["packFormat"] is None:
        notes.append("没有 target.json 与 pack.mcmeta，packFormat 无法确定，请查资源包格式对照表，不要按版本号猜。")
    return resolved


def target_from_path(path: Path) -> dict:
    if path.is_dir():
        return target_from_directory(path)
    if path.suffix.lower() in {".mrpack", ".zip"}:
        try:
            with zipfile.ZipFile(path) as archive:
                raw = archive.read("modrinth.index.json")
        except (OSError, KeyError, zipfile.BadZipFile) as error:
            raise CliError(f"读不了 .mrpack 里的 modrinth.index.json：{path}：{error}") from error
        return detect_from_index(json.loads(raw.decode("utf-8")))
    name = path.name
    data = read_json(path)
    if name == "modrinth.index.json":
        return detect_from_index(data)
    if name == "manifest.json":
        return detect_from_curseforge(data)
    if name == "mmc-pack.json":
        return detect_from_mmc_pack(data)
    return detect_from_version_json(data)


def cmd_target(args: argparse.Namespace) -> int:
    path = Path(args.path)
    if not path.exists():
        raise CliError(f"路径不存在：{path}")
    result = target_from_path(path)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    rows = [
        ["minecraft", str(result.get("minecraft") or "未知"), str(result.get("source") or "-")],
        ["loader", str(result.get("loader") or "未知"), str(result.get("source") or "-")],
        ["loaderVersion", str(result.get("loaderVersion") or "未知"), str(result.get("source") or "-")],
        ["packFormat", str(result.get("packFormat") if result.get("packFormat") is not None else "未知"), "target.json / pack.mcmeta"],
    ]
    print_table(["字段", "值", "来源"], rows)
    for note in result.get("notes") or []:
        print(f"- {note}")
    if not result.get("minecraft"):
        print("提醒：没有推出 MC 版本，请按 mc-pack-target 的说明让用户确认，不要猜。", file=sys.stderr)
    return 0


# ---------------------------------------------------------------------------
# scan / diff: mod metadata out of jars
# ---------------------------------------------------------------------------


def _parse_mods_toml(text: str) -> dict | None:
    if tomllib is not None:
        try:
            data = tomllib.loads(text)
        except Exception:  # noqa: BLE001 - malformed TOML is a reported problem, not a crash
            return None
        mods = data.get("mods")
        if isinstance(mods, list) and mods and isinstance(mods[0], dict):
            first = mods[0]
            deps: list[dict] = []
            for entries in (data.get("dependencies") or {}).values():
                if isinstance(entries, list):
                    deps.extend(entry for entry in entries if isinstance(entry, dict))
            return {
                "modId": first.get("modId"),
                "version": first.get("version"),
                "deps": deps,
                "format": "forge",
            }
        return None
    mod_id = re.search(r'modId\s*=\s*"([^"]+)"', text)
    version = re.search(r'\bversion\s*=\s*"([^"]+)"', text)
    if not mod_id:
        return None
    deps = []
    for block in re.findall(r"\[\[dependencies\.[^\]]+\]\](.*?)(?=\n\[|\Z)", text, re.S):
        dep_id = re.search(r'modId\s*=\s*"([^"]+)"', block)
        mandatory = re.search(r"mandatory\s*=\s*(\w+)", block)
        version_range = re.search(r'versionRange\s*=\s*"([^"]*)"', block)
        side = re.search(r'side\s*=\s*"([^"]*)"', block)
        if dep_id:
            deps.append({
                "modId": dep_id.group(1),
                "mandatory": (mandatory.group(1) if mandatory else "true").lower() == "true",
                "versionRange": version_range.group(1) if version_range else "",
                "side": (side.group(1) if side else "BOTH").upper(),
            })
    return {
        "modId": mod_id.group(1),
        "version": version.group(1) if version else "",
        "deps": deps,
        "format": "forge",
    }


def _parse_fabric_json(text: str) -> dict | None:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict) or not data.get("id"):
        return None
    deps = []
    for key, value in (data.get("depends") or {}).items():
        deps.append({
            "modId": key,
            "mandatory": True,
            "versionRange": str(value),
            "side": "BOTH",
        })
    environment = str(data.get("environment") or "*").lower()
    side = {"client": "client", "server": "server"}.get(environment, "both")
    return {"modId": data.get("id"), "version": data.get("version"), "deps": deps, "side": side, "format": "fabric"}


def jar_metadata(jar_path: Path) -> dict | None:
    try:
        archive = zipfile.ZipFile(jar_path)
    except (OSError, zipfile.BadZipFile):
        return None
    with archive:
        names = archive.namelist()
        nested = [name for name in names if NESTED_JAR_PATTERN.match(name)]
        parsed: dict | None = None
        if "META-INF/mods.toml" in names:
            parsed = _parse_mods_toml(archive.read("META-INF/mods.toml").decode("utf-8", "replace"))
        if parsed is None and "fabric.mod.json" in names:
            parsed = _parse_fabric_json(archive.read("fabric.mod.json").decode("utf-8", "replace"))
        if parsed is None:
            return None
        parsed["jar"] = jar_path.name
        parsed["nested"] = []
        for name in nested[:10]:
            try:
                inner = zipfile.ZipFile(io.BytesIO(archive.read(name)))
                with inner:
                    inner_names = inner.namelist()
                    inner_parsed = None
                    if "META-INF/mods.toml" in inner_names:
                        inner_parsed = _parse_mods_toml(inner.read("META-INF/mods.toml").decode("utf-8", "replace"))
                    if inner_parsed is None and "fabric.mod.json" in inner_names:
                        inner_parsed = _parse_fabric_json(inner.read("fabric.mod.json").decode("utf-8", "replace"))
                    parsed["nested"].append(inner_parsed["modId"] if inner_parsed else Path(name).name)
            except (OSError, zipfile.BadZipFile):
                parsed["nested"].append(Path(name).name)
        if parsed.get("format") == "forge":
            sides = {str(dep.get("side", "BOTH")).upper() for dep in parsed.get("deps", []) if dep.get("modId") != "minecraft"}
            if sides == {"CLIENT"}:
                parsed["side"] = "client"
            elif sides == {"SERVER"}:
                parsed["side"] = "server"
            else:
                parsed["side"] = "both"
        else:
            parsed.setdefault("side", "both")
        return parsed


def mods_directory(pack_path: Path, override: str | None) -> Path:
    if override:
        directory = Path(override)
        if not directory.is_dir():
            raise CliError(f"mods 目录不存在：{directory}")
        return directory
    for candidate in (pack_path / "mods", pack_path / ".minecraft" / "mods"):
        if candidate.is_dir():
            return candidate
    raise CliError(f"找不到 mods 目录：{pack_path}（用 --mods 指定）")


def scan_pack(pack_path: Path, override: str | None = None, hashes: bool = False) -> dict:
    directory = mods_directory(pack_path, override)
    records: list[dict] = []
    problems: list[str] = []
    invalid: list[str] = []
    for jar in sorted(directory.glob("*.jar")):
        metadata = jar_metadata(jar)
        if metadata is None:
            invalid.append(jar.name)
            continue
        if hashes:
            metadata["sha1"] = file_hash(jar, "sha1")
            metadata["size"] = jar.stat().st_size
        records.append(metadata)
    disabled = directory / "_disabled"
    records.sort(key=lambda item: (str(item.get("modId")), str(item.get("version"))))
    by_id: dict[str, list[dict]] = {}
    for record in records:
        by_id.setdefault(str(record.get("modId")), []).append(record)
    for mod_id, items in sorted(by_id.items()):
        if len(items) > 1:
            jars = "、".join(str(item.get("jar")) for item in items)
            problems.append(f"重复 modId：{mod_id}（{jars}）")
    known = {key.lower() for key in by_id}
    for record in records:
        for dep in record.get("deps") or []:
            dep_id = str(dep.get("modId") or "")
            if not dep_id or not dep.get("mandatory"):
                continue
            if dep_id.lower() in known or dep_id.lower() in BUILTIN_DEPENDENCIES:
                continue
            problems.append(f"缺强制前置：{record.get('modId')} 需要 {dep_id}（{record.get('jar')}）")
    for name in invalid:
        problems.append(f"无效 jar（读不出 mods.toml / fabric.mod.json）：{name}")
    return {
        "mods_dir": str(directory),
        "jars": len(records) + len(invalid),
        "mods": records,
        "problems": problems,
        "invalid": invalid,
        "disabled_jars": len(list(disabled.glob("*.jar"))) if disabled.is_dir() else 0,
        "hashed": hashes,
    }


def write_mods_csv(result: dict, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["modId", "version", "jar", "side", "depends", "nested", "sha1", "size_bytes"])
        for record in result["mods"]:
            depends = "; ".join(
                f"{dep.get('modId')}{'!' if dep.get('mandatory') else '?'}"
                f"{('@' + str(dep.get('versionRange'))) if dep.get('versionRange') else ''}"
                for dep in record.get("deps") or []
            )
            writer.writerow([
                record.get("modId", ""),
                record.get("version", ""),
                record.get("jar", ""),
                record.get("side", "both"),
                depends,
                ",".join(record.get("nested") or []),
                record.get("sha1", ""),
                record.get("size", ""),
            ])


def cmd_scan(args: argparse.Namespace) -> int:
    pack_path = Path(args.pack)
    if not pack_path.exists():
        raise CliError(f"路径不存在：{pack_path}")
    result = scan_pack(pack_path, args.mods, getattr(args, "hashes", False))
    out = Path(args.out) if args.out else pack_path / "work-scan" / "mods.csv"
    write_mods_csv(result, out)
    if args.json:
        print(json.dumps({**result, "out": str(out)}, ensure_ascii=False, indent=2))
        return 0
    print(f"mods 目录：{result['mods_dir']}")
    print(f"jar 数：{result['jars']}  mod 数：{len(result['mods'])}  禁用区：{result['disabled_jars']}")
    print(f"已写出：{out}")
    if result["hashed"]:
        print("已计算 sha1 与字节数（--hashes）")
    if result["problems"]:
        print(f"问题 {len(result['problems'])} 条：")
        for line in result["problems"][:10]:
            print(f"- {line}")
        if len(result["problems"]) > 10:
            print(f"- …另有 {len(result['problems']) - 10} 条，见 CSV 与报告")
    else:
        print("未发现重复 modId、缺失强制前置或无效 jar。")
    return 0


def cmd_diff(args: argparse.Namespace) -> int:
    hashes = getattr(args, "hashes", False)
    left = scan_pack(Path(args.a), args.mods_a, hashes)
    right = scan_pack(Path(args.b), args.mods_b, hashes)
    left_by_id = {str(item.get("modId")): item for item in left["mods"]}
    right_by_id = {str(item.get("modId")): item for item in right["mods"]}
    only_left = sorted(set(left_by_id) - set(right_by_id))
    only_right = sorted(set(right_by_id) - set(left_by_id))
    changed = sorted(
        mod_id for mod_id in set(left_by_id) & set(right_by_id)
        if str(left_by_id[mod_id].get("version")) != str(right_by_id[mod_id].get("version"))
    )
    common = sorted(set(left_by_id) & set(right_by_id))
    left_by_jar = {str(item.get("jar")): item for item in left["mods"]}
    right_by_jar = {str(item.get("jar")): item for item in right["mods"]}
    same_name_changed = sorted(
        name for name in set(left_by_jar) & set(right_by_jar)
        if hashes
        and left_by_jar[name].get("sha1")
        and right_by_jar[name].get("sha1")
        and left_by_jar[name]["sha1"] != right_by_jar[name]["sha1"]
    )
    same_version_changed = sorted(
        mod_id for mod_id in common
        if hashes
        and str(left_by_id[mod_id].get("version")) == str(right_by_id[mod_id].get("version"))
        and left_by_id[mod_id].get("sha1")
        and right_by_id[mod_id].get("sha1")
        and left_by_id[mod_id]["sha1"] != right_by_id[mod_id]["sha1"]
    )
    stamp = datetime.now(timezone.utc).astimezone().strftime("%Y%m%d-%H%M%S")
    out = Path(args.out) if args.out else Path(args.a) / "work-scan" / f"diff-{stamp}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# 整合包差异 {Path(args.a).name} vs {Path(args.b).name}",
        "",
        f"- 公共：{len(common)}",
        f"- 仅 A：{len(only_left)}",
        f"- 仅 B：{len(only_right)}",
        f"- 版本不同：{len(changed)}",
        f"- 同名 jar 内容不同：{len(same_name_changed)}",
        f"- 同 modId 同版本但内容不同：{len(same_version_changed)}",
        "",
        "## 版本不同",
        "",
        "| modId | A | B |",
        "|---|---|---|",
    ]
    for mod_id in changed:
        lines.append(f"| {mod_id} | {left_by_id[mod_id].get('version')} | {right_by_id[mod_id].get('version')} |")
    lines += ["", "## 同名 jar 内容不同", ""]
    lines += [f"- {name}" for name in same_name_changed] or ["- （无，或未用 --hashes）"]
    lines += ["", "## 同 modId 同版本但内容不同", ""]
    lines += [f"- {mod_id}" for mod_id in same_version_changed] or ["- （无，或未用 --hashes）"]
    lines += ["", "## 仅 A", ""]
    lines += [f"- {mod_id}" for mod_id in only_left] or ["- （无）"]
    lines += ["", "## 仅 B", ""]
    lines += [f"- {mod_id}" for mod_id in only_right] or ["- （无）"]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps({
            "common": len(common), "only_a": only_left, "only_b": only_right,
            "changed": {mod_id: [left_by_id[mod_id].get("version"), right_by_id[mod_id].get("version")] for mod_id in changed},
            "same_name_changed": same_name_changed,
            "same_version_changed": same_version_changed,
            "out": str(out),
        }, ensure_ascii=False, indent=2))
        return 0
    print(f"公共 {len(common)}  仅 A {len(only_left)}  仅 B {len(only_right)}  版本不同 {len(changed)}")
    if hashes:
        print(f"同名不同内容 {len(same_name_changed)}  同版本不同内容 {len(same_version_changed)}")
    for mod_id in changed[:20]:
        print(f"~ {mod_id}: {left_by_id[mod_id].get('version')} → {right_by_id[mod_id].get('version')}")
    for mod_id in only_left[:20]:
        print(f"- {mod_id}")
    for mod_id in only_right[:20]:
        print(f"+ {mod_id}")
    print(f"报告已写：{out}")
    return 0


# ---------------------------------------------------------------------------
# multi-format pack output
# ---------------------------------------------------------------------------

LOADER_MAIN_CLASS = {
    "forge": "cpw.mods.bootstraplauncher.BootstrapLauncher",
    "neoforge": "cpw.mods.bootstraplauncher.BootstrapLauncher",
    "fabric": "net.fabricmc.loader.impl.launch.knot.KnotClient",
    "quilt": "org.quiltmc.loader.impl.launch.knot.KnotClient",
}

LOADER_ARTIFACT = {
    "forge": "net.minecraftforge:forge:{mc}-{version}",
    "neoforge": "net.neoforged:neoforge:{version}",
    "fabric": "net.fabricmc:fabric-loader:{version}",
    "quilt": "org.quiltmc:quilt-loader:{version}",
}


def slugify(text: str, fallback: str = "modpack") -> str:
    slug = re.sub(r"[^0-9A-Za-z._-]+", "-", str(text).strip()).strip("-._")
    return slug or fallback


def index_dependencies(index: dict) -> tuple[str | None, str | None, str | None]:
    deps = index.get("dependencies")
    if not isinstance(deps, dict):
        deps = {}
    loader = None
    loader_version = None
    for key, name in (("forge", "forge"), ("neoforge", "neoforge"), ("fabric-loader", "fabric"), ("quilt-loader", "quilt")):
        if key in deps:
            loader, loader_version = name, deps[key]
            break
    return deps.get("minecraft"), loader, loader_version


def build_version_json(index: dict, name: str) -> dict:
    minecraft, loader, loader_version = index_dependencies(index)
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    libraries = []
    if loader and loader_version and loader in LOADER_ARTIFACT:
        libraries.append({
            "name": LOADER_ARTIFACT[loader].format(mc=minecraft or "", version=loader_version),
            "serverreq": False,
        })
    document = {
        "id": name,
        "type": "release",
        "time": now,
        "releaseTime": now,
        "inheritsFrom": minecraft or "unknown",
        "libraries": libraries,
    }
    if loader in LOADER_MAIN_CLASS:
        document["mainClass"] = LOADER_MAIN_CLASS[loader]
    return document


def build_curseforge_manifest(index: dict, args: argparse.Namespace) -> dict:
    minecraft, loader, loader_version = index_dependencies(index)
    source = Path(args.source)
    meta_path = source / "curseforge.json"
    files: list[dict] = []
    if meta_path.is_file():
        data = read_json(meta_path)
        entries = data.get("files") if isinstance(data, dict) else None
        for entry in entries or []:
            if not isinstance(entry, dict):
                continue
            path = entry.get("path")
            project = entry.get("projectID")
            file_id = entry.get("fileID")
            if not isinstance(path, str) or project is None or file_id is None:
                continue
            files.append({"projectID": project, "fileID": file_id, "required": bool(entry.get("required", True))})
    mod_loaders = []
    if loader and loader_version:
        raw = "fabric-loader" if loader == "fabric" else ("quilt-loader" if loader == "quilt" else loader)
        mod_loaders.append({"id": f"{raw}-{loader_version}", "primary": True})
    return {
        "manifestType": "minecraftModpack",
        "manifestVersion": 1,
        "name": index.get("name"),
        "version": index.get("versionId"),
        "author": args.author or "unknown",
        "minecraft": {"version": minecraft, "modLoaders": mod_loaders},
        "files": files,
        "overrides": "overrides",
    }


def write_zip(output: Path, files: list[tuple[Path, str]], generated: dict[str, str]) -> None:
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path, arcname in files:
            archive.write(path, arcname)
        for arcname, text in generated.items():
            archive.writestr(arcname, text)


def remap_overrides(entries: list[tuple[Path, str]], keep_prefix: str | None) -> list[tuple[Path, str]]:
    remapped: list[tuple[Path, str]] = []
    for path, arcname in entries:
        if arcname == "modrinth.index.json":
            continue
        body = None
        for prefix in ("overrides/", "client-overrides/", "server-overrides/"):
            if arcname.startswith(prefix):
                body = arcname[len(prefix):]
                break
        if body is None:
            continue
        remapped.append((path, f"{keep_prefix or ''}{body}"))
    return remapped


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Modrinth 整合包辅助工具：search / resolve / verify / pack / target / scan / diff。",
    )
    parser.add_argument("--json", action="store_true", help="输出 JSON，便于脚本处理。")
    subparsers = parser.add_subparsers(dest="command", required=True)

    def add_json_flag(sub: argparse.ArgumentParser) -> None:
        sub.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="输出 JSON。")

    search = subparsers.add_parser("search", help="在 Modrinth 搜索 mod。")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=10)
    search.add_argument("--mc", help="Minecraft 版本，例如 1.20.1。")
    search.add_argument("--loader", help="forge / neoforge / fabric / quilt。")
    search.add_argument("--target", help="target.json 路径；提供后自动读 minecraft/loader。")
    search.set_defaults(func=cmd_search)

    resolve = subparsers.add_parser("resolve", help="解析项目在指定 MC/加载器下的版本。")
    resolve.add_argument("project", help="Modrinth 项目 slug 或 project id。")
    resolve.add_argument("--limit", type=int, default=3)
    resolve.add_argument("--mc")
    resolve.add_argument("--loader")
    resolve.add_argument("--target")
    resolve.set_defaults(func=cmd_resolve)

    verify = subparsers.add_parser("verify", help="按清单校验本地文件哈希。")
    verify.add_argument("manifest", help="modrinth.index.json 或 .mrpack 路径。")
    verify.add_argument("--root", help="实例根目录；默认用清单所在目录。")
    verify.add_argument("--fetch", action="store_true", help="缺失文件按清单 URL 下载。")
    verify.set_defaults(func=cmd_verify)

    pack = subparsers.add_parser("pack", help="从源目录出包：mrpack / pcl / curseforge。")
    pack.add_argument("source", help="包含 modrinth.index.json 的源目录。")
    pack.add_argument("output", help="输出路径（.mrpack 或 .zip）。")
    pack.add_argument("--force", action="store_true", help="覆盖已有输出。")
    pack.add_argument("--format", default="mrpack", choices=["mrpack", "pcl", "curseforge"], help="输出格式，默认 mrpack。")
    pack.add_argument("--name", help="PCL 实例 id，默认由包名生成。")
    pack.add_argument("--author", help="CurseForge manifest 的作者字段。")
    add_json_flag(pack)
    pack.set_defaults(func=cmd_pack)

    target = subparsers.add_parser("target", help="从启动器元数据推导 MC / 加载器 / 构建号。")
    target.add_argument("path", help="实例目录、整合包目录，或清单/版本 JSON 路径。")
    add_json_flag(target)
    target.set_defaults(func=cmd_target)

    scan = subparsers.add_parser("scan", help="扫描 mods，写 mods.csv 并报告重复/缺前置/无效 jar。")
    scan.add_argument("pack", help="实例或整合包目录（含 mods/）。")
    scan.add_argument("--mods", help="直接指定 mods 目录。")
    scan.add_argument("--out", help="CSV 输出路径，默认 <pack>/work-scan/mods.csv。")
    scan.add_argument("--hashes", action="store_true", help="额外计算每个 jar 的 sha1 与字节数。")
    add_json_flag(scan)
    scan.set_defaults(func=cmd_scan)

    diff = subparsers.add_parser("diff", help="按 modId 对比两个整合包。")
    diff.add_argument("a", help="整合包 A 目录。")
    diff.add_argument("b", help="整合包 B 目录。")
    diff.add_argument("--mods-a", help="A 的 mods 目录。")
    diff.add_argument("--mods-b", help="B 的 mods 目录。")
    diff.add_argument("--out", help="差异报告（Markdown）输出路径。")
    diff.add_argument("--hashes", action="store_true", help="同名 jar 比对 sha1，报告内容差异。")
    add_json_flag(diff)
    diff.set_defaults(func=cmd_diff)

    return parser


def main() -> int:
    configure_stdout()
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except CliError as error:
        print(f"错误：{error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
