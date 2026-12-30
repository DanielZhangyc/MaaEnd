#!/usr/bin/env python3
"""Idempotently inject the FineWine-Background controller into MaaEnd assets.

Designed to eliminate merge conflicts on frequently edited upstream task JSON/JSONC
files during automated upstream syncs:
  1. Ensures `FineWine-Background` is registered in `assets/interface.json`
     (WITHOUT mounting `./resource_macos`, preserving pure Win32 VK codes).
  2. Ensures `controller.FineWine-Background.{label,description}` exists in all
     `assets/locales/interface/*.json` files.
  3. Appends `"FineWine-Background"` to every `"controller": [...]` list in
     `assets/tasks/*.json` that supports `"Linux-ScreenCast"` or
     `"MacOS-Background"` (excluding platform-specific launcher/closer tasks).
  4. Restricts `"type": "hotkey"` options in `assets/tasks/**/*.json` (e.g.
     `assets/tasks/setting/Keymap.json`) to non-FineWine controllers so MXU
     does not compile hotkeys to macOS CGKeyCodes for `FineWine-Background`
     (whose `type` is `"MacOS"` but consumes Win32 VK codes from `./resource`).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent

SKIP_TASK_FILES = {
    "CloseGamePC.json",
    "LaunchGameLinux.json",
    "LaunchGamePC.json",
    "LaunchGameMacOS.json",
}

INTERFACE_CONTROLLER = {
    "name": "FineWine-Background",
    "label": "$controller.FineWine-Background.label",
    "description": "$controller.FineWine-Background.description",
    "type": "MacOS",
    "macos": {
        "title_regex": "Endfield",
        "screencap": "ScreenCaptureKit",
        "input": "PostToPid",
    },
}

LOCALE_ENTRIES = {
    "zh_cn.json": {
        "label": "FineWine 后台 (macOS)",
        "description": "macOS 通过 FineWine 后台自动化桥接（ScreenCaptureKit + winemac.drv IPC）连接终末地 PC 客户端，无需挂载 resource_macos，统一使用 Win32 VK 键码，支持同桌面遮挡后台运行与 3D 视角相对移动。",
    },
    "zh_tw.json": {
        "label": "FineWine 背景 (macOS)",
        "description": "macOS 透過 FineWine 背景自動化橋接（ScreenCaptureKit + winemac.drv IPC）連接終末地 PC 用戶端，無需掛載 resource_macos，統一使用 Win32 VK 鍵碼，支援同桌面遮擋背景運行與 3D 視角相對移動。",
    },
    "en_us.json": {
        "label": "FineWine Background (macOS)",
        "description": "Connects to the Endfield PC client on macOS via the FineWine background automation bridge (ScreenCaptureKit + winemac.drv IPC) using pure Win32 VK keycodes without resource_macos; supports same-Space occluded background capture and 3D relative camera movement.",
    },
    "ja_jp.json": {
        "label": "FineWine バックグラウンド (macOS)",
        "description": "macOS の FineWine バックグラウンド自動化ブリッジ（ScreenCaptureKit + winemac.drv IPC）経由で PC 版エンドフィールドに接続します。resource_macos を使用せず Win32 VK キーコードで統一し、同一デスクトップ遮蔽時のバックグラウンド動作と 3D 相対視点移動に対応します。",
    },
    "ko_kr.json": {
        "label": "FineWine 백그라운드 (macOS)",
        "description": "macOS에서 FineWine 백그라운드 자동화 브리지(ScreenCaptureKit + winemac.drv IPC)로 PC版 엔드필드에 연결합니다. resource_macos 없이 순수 Win32 VK 키 코드를 사용하며, 동일 데스크톱 가림 백그라운드 실행과 3D 상대 시점 이동을 지원합니다.",
    },
}

CONTROLLER_ARRAY_RE = re.compile(
    r'("controller"\s*:\s*\[)(.*?)(\])',
    re.DOTALL,
)


INTERFACE_SNIPPET = """        },
        {
            "name": "FineWine-Background",
            "label": "$controller.FineWine-Background.label",
            "description": "$controller.FineWine-Background.description",
            "type": "MacOS",
            "macos": {
                "title_regex": "Endfield",
                "screencap": "ScreenCaptureKit",
                "input": "PostToPid"
            }
        }"""


def sync_interface_json(check: bool) -> bool:
    path = REPO_ROOT / "assets" / "interface.json"
    text = path.read_text(encoding="utf-8")
    if '"name": "FineWine-Background"' in text:
        return False
    if check:
        return True
    # Insert right after the closing brace of the MacOS-Background controller object
    pattern = re.compile(
        r'("name"\s*:\s*"MacOS-Background".*?\n        \})',
        re.DOTALL,
    )
    updated, count = pattern.subn(
        lambda m: m.group(1)[:-len("        }")] + INTERFACE_SNIPPET,
        text,
        count=1,
    )
    if count != 1:
        raise RuntimeError("Could not locate MacOS-Background controller block in assets/interface.json")
    path.write_text(updated, encoding="utf-8")
    return True


def sync_locales(check: bool) -> list[Path]:
    changed: list[Path] = []
    locale_dir = REPO_ROOT / "assets" / "locales" / "interface"
    for filename, entry in LOCALE_ENTRIES.items():
        path = locale_dir / filename
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        k_desc = "controller.FineWine-Background.description"
        k_label = "controller.FineWine-Background.label"
        if k_desc in data and k_label in data:
            continue
        changed.append(path)
        if not check:
            data[k_desc] = entry["description"]
            data[k_label] = entry["label"]
            sorted_data = dict(sorted(data.items()))
            path.write_text(json.dumps(sorted_data, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    return changed


def inject_into_controller_block(match: re.Match[str]) -> str:
    prefix, body, suffix = match.group(1), match.group(2), match.group(3)
    if '"FineWine-Background"' in body:
        return match.group(0)
    if '"Linux-ScreenCast"' not in body and '"MacOS-Background"' not in body:
        return match.group(0)

    lines = body.splitlines(keepends=True)
    if len(lines) <= 1:
        # Single-line array fallback
        return f'{prefix}{body}, "FineWine-Background"{suffix}'

    # Detect indentation from existing quoted string entries
    indent = "                "
    insert_idx = None
    for idx, line in enumerate(lines):
        m = re.match(r'^(\s*)"([^"]+)"', line)
        if m:
            indent = m.group(1)
            val = m.group(2)
            if val > "FineWine-Background" and insert_idx is None:
                insert_idx = idx
                break

    new_line = f'{indent}"FineWine-Background",\n'
    if insert_idx is not None:
        lines.insert(insert_idx, new_line)
    else:
        # Append after last string line, adding trailing comma to previous entry if needed
        last_str_idx = None
        for idx, line in enumerate(lines):
            if re.match(r'^\s*"[^"]+"', line):
                last_str_idx = idx
        if last_str_idx is not None:
            if not lines[last_str_idx].rstrip().endswith(","):
                lines[last_str_idx] = lines[last_str_idx].rstrip("\r\n") + ",\n"
            lines.insert(last_str_idx + 1, f'{indent}"FineWine-Background"\n')
        else:
            lines.append(new_line)
    return prefix + "".join(lines) + suffix


def sync_tasks(check: bool) -> list[Path]:
    changed: list[Path] = []
    tasks_dir = REPO_ROOT / "assets" / "tasks"
    for path in sorted(tasks_dir.glob("*.json")):
        if path.name in SKIP_TASK_FILES:
            continue
        original = path.read_text(encoding="utf-8")
        updated = CONTROLLER_ARRAY_RE.sub(inject_into_controller_block, original)
        if updated != original:
            changed.append(path)
            if not check:
                path.write_text(updated, encoding="utf-8")
    return changed


JSONC_TOKEN_RE = re.compile(
    r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/',
    re.DOTALL,
)
TRAILING_COMMA_RE = re.compile(r',(\s*[}\]])')


def load_jsonc(text: str):
    stripped = JSONC_TOKEN_RE.sub(
        lambda m: m.group(0) if m.group(0).startswith('"') else "",
        text,
    )
    stripped = TRAILING_COMMA_RE.sub(r"\1", stripped)
    return json.loads(stripped)


def sync_hotkey_options(check: bool) -> list[Path]:
    """Exclude FineWine-Background from `type: hotkey` options (e.g. Keymap.json).

    MXU translates `type: hotkey` strings using `controller.type` (with a special-case
    Win32 override only for Linux `use_win32_vk_code`). Because `FineWine-Background`
    has `type: "MacOS"` yet expects Win32 VK codes from `./resource`, leaving hotkey
    options unfiltered causes MXU to overwrite nodes like `AutoCollectClickKey` (F=70)
    and `__TakePhotoHoldR` (R=82) with macOS CGKeyCodes (3, 15, ...).
    """
    interface_path = REPO_ROOT / "assets" / "interface.json"
    interface_data = load_jsonc(interface_path.read_text(encoding="utf-8"))
    allowed_controllers = [
        c["name"]
        for c in interface_data.get("controller", [])
        if isinstance(c, dict) and c.get("name") and c["name"] != "FineWine-Background"
    ]

    changed: list[Path] = []
    tasks_dir = REPO_ROOT / "assets" / "tasks"
    for path in sorted(tasks_dir.rglob("*.json")):
        text = path.read_text(encoding="utf-8")
        if '"hotkey"' not in text:
            continue
        data = load_jsonc(text)
        options = data.get("option")
        if not isinstance(options, dict):
            continue
        file_dirty = False
        for opt in options.values():
            if not isinstance(opt, dict) or opt.get("type") != "hotkey":
                continue
            if opt.get("controller") != allowed_controllers:
                file_dirty = True
                if not check:
                    # Insert "controller" cleanly right after "type"
                    rebuilt: dict = {}
                    for k, v in opt.items():
                        if k == "controller":
                            continue
                        rebuilt[k] = v
                        if k == "type":
                            rebuilt["controller"] = allowed_controllers
                    opt.clear()
                    opt.update(rebuilt)
        if file_dirty:
            changed.append(path)
            if not check:
                path.write_text(json.dumps(data, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(description="Inject FineWine-Background into MaaEnd assets.")
    parser.add_argument("--check", action="store_true", help="Exit 1 if any file needs updating.")
    args = parser.parse_args()

    dirty_files: list[str] = []
    if sync_interface_json(args.check):
        dirty_files.append("assets/interface.json")
    dirty_files.extend(str(p.relative_to(REPO_ROOT)) for p in sync_locales(args.check))
    dirty_files.extend(str(p.relative_to(REPO_ROOT)) for p in sync_tasks(args.check))
    dirty_files.extend(str(p.relative_to(REPO_ROOT)) for p in sync_hotkey_options(args.check))

    if args.check:
        if dirty_files:
            print("Files missing FineWine-Background:", ", ".join(dirty_files))
            return 1
        print("OK: FineWine-Background assets are in sync.")
        return 0

    print(f"Updated {len(dirty_files)} file(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
