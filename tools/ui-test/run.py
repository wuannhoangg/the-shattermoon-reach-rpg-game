#!/usr/bin/env python3
"""Playwright UI smoke/audit runner for Tàn Nguyệt.

Only the local game is touched.  The runner deliberately continues after a
state failure so one broken modal does not hide problems in the other states.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, sync_playwright


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = ROOT / "tools" / "ui-test" / "out"
BASE_URL = "http://localhost:8100/"

PHONE_UA = (
    "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Mobile Safari/537.36"
)
TABLET_UA = (
    "Mozilla/5.0 (Linux; Android 13; Tablet) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
)

PROFILES: dict[str, list[dict[str, Any]]] = {
    "desktop": [
        {"name": "1920x1080", "width": 1920, "height": 1080, "dpr": 1, "touch": False, "mobile": False},
        {"name": "1366x768", "width": 1366, "height": 768, "dpr": 1, "touch": False, "mobile": False},
        {"name": "1280x720", "width": 1280, "height": 720, "dpr": 1, "touch": False, "mobile": False},
        {"name": "1024x768", "width": 1024, "height": 768, "dpr": 1, "touch": False, "mobile": False},
    ],
    "phone-portrait": [
        {"name": "360x640", "width": 360, "height": 640, "dpr": 1, "touch": True, "mobile": True, "ua": PHONE_UA},
        {"name": "375x667", "width": 375, "height": 667, "dpr": 1, "touch": True, "mobile": True, "ua": PHONE_UA},
        {"name": "390x844", "width": 390, "height": 844, "dpr": 1, "touch": True, "mobile": True, "ua": PHONE_UA},
        {"name": "412x915", "width": 412, "height": 915, "dpr": 1, "touch": True, "mobile": True, "ua": PHONE_UA},
        {"name": "430x932", "width": 430, "height": 932, "dpr": 1, "touch": True, "mobile": True, "ua": PHONE_UA},
    ],
    "phone-landscape": [
        {"name": "640x360", "width": 640, "height": 360, "dpr": 1, "touch": True, "mobile": True, "ua": PHONE_UA},
        {"name": "667x375", "width": 667, "height": 375, "dpr": 1, "touch": True, "mobile": True, "ua": PHONE_UA},
        {"name": "844x390", "width": 844, "height": 390, "dpr": 1, "touch": True, "mobile": True, "ua": PHONE_UA},
        {"name": "915x412", "width": 915, "height": 412, "dpr": 1, "touch": True, "mobile": True, "ua": PHONE_UA},
        {"name": "932x430", "width": 932, "height": 430, "dpr": 1, "touch": True, "mobile": True, "ua": PHONE_UA},
    ],
    "tablet": [
        {"name": "768x1024", "width": 768, "height": 1024, "dpr": 1, "touch": False, "mobile": False},
        {"name": "1024x768", "width": 1024, "height": 768, "dpr": 1, "touch": False, "mobile": False},
    ],
}

MODALS = [
    "journal", "dex", "races", "items-codex", "album", "party",
    "hero", "bag", "atlas", "tutorial", "saves", "settings",
]

METRICS_JS = r"""
() => {
  const vw = innerWidth, vh = innerHeight;
  const visible = el => {
    const s = getComputedStyle(el), r = el.getBoundingClientRect();
    return !el.closest('[hidden],[aria-hidden="true"],.sr-only') &&
      s.display !== 'none' && s.visibility !== 'hidden' && s.visibility !== 'collapse' &&
      s.opacity !== '0' && s.pointerEvents !== 'none' &&
      r.width > 0 && r.height > 0;
  };
  const renderedUi = el => visible(el) && !el.closest('svg,canvas');
  const hasDirectText = el => [...el.childNodes].some(n => n.nodeType === Node.TEXT_NODE && n.textContent.trim());
  const hasScrollAncestor = el => {
    for (let p = el.parentElement; p; p = p.parentElement) {
      const s = getComputedStyle(p);
      if ((s.overflowX === 'auto' || s.overflowX === 'scroll' || s.overflowY === 'auto' || s.overflowY === 'scroll') &&
          (p.scrollWidth > p.clientWidth + 1 || p.scrollHeight > p.clientHeight + 1)) return true;
    }
    return false;
  };
  const esc = s => String(s || '').replace(/[^a-zA-Z0-9_-]/g, '').slice(0, 3);
  const selector = el => {
    if (el.id) return `${el.tagName.toLowerCase()}#${el.id}`;
    const cls = [...el.classList].slice(0, 2).map(esc).filter(Boolean).join('.');
    return `${el.tagName.toLowerCase()}${cls ? '.' + cls : ''}`;
  };
  const area = r => Math.max(0, r.width) * Math.max(0, r.height);
  const clickable = [...document.querySelectorAll('button,a,[data-act],[role="button"],input')]
    .filter(el => renderedUi(el) && !el.disabled);
  const outside = [];
  for (const el of [...document.querySelectorAll('*')]) {
    if (!renderedUi(el) || el.id === 'vtn-backdrop' || el.closest('#vtn-backdrop') || hasScrollAncestor(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.left < -1 || r.right > vw + 1 || r.top < -1 || r.bottom > vh + 1)
      outside.push({selector: selector(el), rect: {left:r.left, top:r.top, right:r.right, bottom:r.bottom, width:r.width, height:r.height}});
    if (outside.length >= 30) break;
  }
  const smallTargets = clickable.filter(el => {
    const r = el.getBoundingClientRect(); return r.width < 40 || r.height < 40;
  }).slice(0, 100).map(el => {
    const r = el.getBoundingClientRect(); return {selector: selector(el), width:r.width, height:r.height};
  });
  const tinyText = [];
  for (const el of [...document.querySelectorAll('body *')]) {
    if (!renderedUi(el) || !hasDirectText(el)) continue;
    const fs = parseFloat(getComputedStyle(el).fontSize);
    if (fs < 11) tinyText.push({selector: selector(el), fontSize: fs});
  }
  const clipped = [...document.querySelectorAll('body *')].filter(el => {
    if (!renderedUi(el) || !hasDirectText(el)) return false;
    const s = getComputedStyle(el);
    if (s.textOverflow === 'ellipsis' || s.webkitLineClamp !== 'none') return false;
    return (s.overflowX === 'hidden' || s.overflowX === 'clip' || s.overflowY === 'hidden' || s.overflowY === 'clip') &&
      (el.scrollWidth > el.clientWidth + 2 || el.scrollHeight > el.clientHeight + 2);
  }).slice(0, 100).map(el => ({selector: selector(el), scrollWidth:el.scrollWidth, clientWidth:el.clientWidth, scrollHeight:el.scrollHeight, clientHeight:el.clientHeight}));
  // Ellipsis detection: visible text elements with text-overflow:ellipsis that are actually truncated
  const ellipsis = [...document.querySelectorAll('body *')].filter(el => {
    if (!renderedUi(el) || !hasDirectText(el)) return false;
    const s = getComputedStyle(el);
    if (s.textOverflow !== 'ellipsis' && s.webkitLineClamp === 'none') return false;
    return el.scrollWidth > el.clientWidth + 1;
  }).slice(0, 100).map(el => ({selector: selector(el), scrollWidth:el.scrollWidth, clientWidth:el.clientWidth, text: el.textContent.trim().slice(0, 60)}));
  // Panel overlap detection for large HUD blocks
  const panels = ['#hero-hud', '#party-hud', '#location', '#nav', 'aside > section', '#hunt-card', '#objective'].map(sel => document.querySelector(sel)).filter(Boolean);
  const panelOverlaps = [];
  for (let i = 0; i < panels.length && panelOverlaps.length < 50; i++) {
    const a = panels[i].getBoundingClientRect(), aa = area(a); if (!aa) continue;
    for (let j = i + 1; j < panels.length; j++) {
      const b = panels[j].getBoundingClientRect();
      const inter = {
        left: Math.max(a.left,b.left), top: Math.max(a.top,b.top),
        right: Math.min(a.right,b.right), bottom: Math.min(a.bottom,b.bottom)
      };
      const ia = Math.max(0, inter.right-inter.left) * Math.max(0, inter.bottom-inter.top);
      if (ia / Math.min(aa, area(b) || 1) > 0.10)
        panelOverlaps.push({a: selector(panels[i]), b: selector(panels[j]), percent: Math.round(ia / Math.min(aa, area(b)) * 100)});
    }
  }
  const overlaps = [];
  for (let i = 0; i < clickable.length && overlaps.length < 100; i++) {
    const a = clickable[i].getBoundingClientRect(), aa = area(a); if (!aa) continue;
    for (let j = i + 1; j < clickable.length; j++) {
      if (clickable[i].contains(clickable[j]) || clickable[j].contains(clickable[i])) continue;
      const b = clickable[j].getBoundingClientRect(), inter = {
        left: Math.max(a.left,b.left), top: Math.max(a.top,b.top),
        right: Math.min(a.right,b.right), bottom: Math.min(a.bottom,b.bottom)
      };
      const ia = Math.max(0, inter.right-inter.left) * Math.max(0, inter.bottom-inter.top);
      if (ia / Math.min(aa, area(b) || 1) > 0.30)
        overlaps.push({a: selector(clickable[i]), b: selector(clickable[j]), percent: Math.round(ia / Math.min(aa, area(b)) * 100)});
    }
  }
  const modal = document.querySelector('.modal');
  let modalOverflow = false;
  if (modal && visible(modal)) {
    const r = modal.getBoundingClientRect();
    modalOverflow = r.height > vh + 1 || r.left < -1 || r.right > vw + 1 || r.top < -1 || r.bottom > vh + 1;
  }
  return {
    overflowX: document.documentElement.scrollWidth > vw,
    outside: outside,
    smallTargets: matchMedia('(pointer: coarse)').matches ? smallTargets : [],
    tinyText: tinyText.slice(0, 100),
    clippedText: clipped,
    ellipsis: ellipsis,
    overlaps: overlaps,
    panelOverlaps: panelOverlaps,
    modalOverflow,
  };
}
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Kiểm thử giao diện Playwright cho Tàn Nguyệt")
    parser.add_argument("--profile", required=True, choices=[*PROFILES, "all"])
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--only", help="title, world, battle hoặc modal-<data-act>")
    parser.add_argument("--size", help="Kích thước lẻ, ví dụ 390x844")
    return parser.parse_args()


def ensure_server() -> subprocess.Popen[str] | None:
    try:
        with urlopen(BASE_URL, timeout=10):
            return None
    except (OSError, URLError):
        proc = subprocess.Popen(
            [sys.executable, "-m", "http.server", "8100", "--directory", str(ROOT / "docs")],
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            try:
                with urlopen(BASE_URL, timeout=1):
                    return proc
            except (OSError, URLError):
                time.sleep(0.15)
        proc.terminate()
        raise RuntimeError("Không thể mở máy chủ cục bộ tại http://localhost:8100/")


def chromium_executable(playwright: Any) -> str:
    """Resolve an installed Chromium when Playwright's versioned hint is stale."""
    hinted = Path(playwright.chromium.executable_path)
    if hinted.is_file():
        return str(hinted)
    candidates = sorted(
        hinted.parents[2].glob("chromium-*/chrome-win64/chrome.exe"),
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    )
    if candidates:
        return str(candidates[0])
    raise RuntimeError(f"Không tìm thấy Chromium đã cài tại {hinted.parent.parent}")


def wanted(only: str | None, state: str) -> bool:
    if not only:
        return True
    value = only.strip().lower()
    aliases = {"title": "title", "world": "world", "battle": "battle"}
    target = aliases.get(value, value if value.startswith("modal-") else "modal-" + value)
    return state == target


def wait_for(page: Page, expression: str, timeout: int = 10000) -> None:
    page.wait_for_function(expression, timeout=timeout)


def short_error(exc: BaseException) -> str:
    return str(exc).replace("\n", " ")[:500]


def collect_state(page: Page, path: Path, state: str, errors: list[dict[str, str]], touch: bool) -> dict[str, Any]:
    record: dict[str, Any] = {"state": state, "screenshot": str(path), "ok": True}
    try:
        page.screenshot(path=str(path), full_page=False)
        record["metrics"] = page.evaluate(METRICS_JS)
    except Exception as exc:  # screenshot/measurement failure is state-local
        record["ok"] = False
        record["error"] = short_error(exc)
        errors.append({"kind": "state", "state": state, "message": record["error"]})
        return record
    if not touch:
        record["metrics"]["smallTargets"] = []
    return record


def click_new_and_enter_world(page: Page) -> None:
    # The game's phone-mode guard blocks portrait interaction by design. Turn
    # it off for this audit run so portrait layouts can still be inspected.
    rotate_off = page.locator('#phone-rotate [data-pr="off"]')
    if rotate_off.count() and rotate_off.is_visible():
        rotate_off.click(timeout=3000)
        wait_for(page, "!document.querySelector('#phone-rotate.on')", 5000)
    page.locator('[data-title-act="new"]').click(timeout=5000)
    wait_for(page, "document.body.classList.contains('creation-mode') && !!document.querySelector('[data-create-step]')", 8000)
    page.locator('[data-create-step="3"]').click(timeout=5000)
    wait_for(page, "!!document.querySelector('#skip-prologue') && !!document.querySelector('[data-act=\"start\"]')", 8000)
    skip = page.locator("#skip-prologue")
    if not skip.is_checked():
        skip.check()
    name = page.locator("#name")
    name.fill("UI Test")
    page.locator('[data-act="start"]').click(timeout=8000)
    wait_for(page, "!!document.querySelector('#world') && !document.body.classList.contains('title-mode') && !!window.VTNGame?.storyState?.()", 15000)
    # start() normally closes the creation modal.  Close a residual modal only
    # when it is a normal game modal; never force-close a battle.
    if page.locator("#overlay.open").count() and not page.locator(".battle-shell").count():
        page.locator("#close-modal").click(timeout=3000)
    wait_for(page, "!document.querySelector('#overlay.open') || !!document.querySelector('.battle-shell')", 5000)
    # Wait for world map to finish loading (assetsReady true, not showing loading screen)
    wait_for(page, """() => {
        const inspect = window.VTNScene?.inspect?.();
        return inspect?.world?.assetsReady === true;
    }""", 40000)


def open_battle(page: Page) -> None:
    page.evaluate(
        """() => {
          const g = window.VTNGame, r = window.VTNRules;
          if (!g?.battle?.()) g?.beginBattle?.('wild', [r.instantiate('M-001', 5)], null, {practice: true, opponent: false});
        }"""
    )
    wait_for(page, "!!document.querySelector('.battle-shell') && !!window.VTNGame?.battle?.()", 10000)


def ensure_nav_action_visible(page: Page, act: str) -> None:
    """Expand the mobile overflow menu when the requested action is hidden."""
    action = page.locator(f'#nav [data-act="{act}"]')
    if action.is_visible():
        return
    nav = page.locator("#nav")
    more = nav.locator(".nav-more")
    if not more.count():
        return
    if "is-open" not in (nav.get_attribute("class") or "").split():
        more.evaluate("(el) => el.click()")
        wait_for(page, "document.querySelector('#nav.is-open')", 3000)
    wait_for(page, f'''document.querySelector('#nav [data-act="{act}"]') && (() => {{ const e=document.querySelector('#nav [data-act="{act}"]'); const r=e.getBoundingClientRect(); return getComputedStyle(e).display !== 'none' && r.width > 0 && r.height > 0; }})()''', 3000)


def run_size(browser: Any, profile: str, spec: dict[str, Any], out_root: Path, only: str | None) -> dict[str, Any]:
    size_dir = out_root / profile / spec["name"]
    size_dir.mkdir(parents=True, exist_ok=True)
    errors: list[dict[str, str]] = []
    console_errors: list[str] = []
    page_errors: list[str] = []
    context_options: dict[str, Any] = {
        "viewport": {"width": spec["width"], "height": spec["height"]},
        "device_scale_factor": spec["dpr"],
    }
    # Desktop and tablet must exercise the real mouse/desktop path.  Only the
    # phone profiles need Playwright's mobile emulation and touch input.
    if profile.startswith("phone-"):
        context_options.update({"has_touch": True, "is_mobile": True})
    if spec.get("ua"):
        context_options["user_agent"] = spec["ua"]
    context = browser.new_context(**context_options)
    page = context.new_page()
    page.on("console", lambda msg: console_errors.append(f"{msg.type}: {msg.text}") if msg.type == "error" else None)
    page.on("pageerror", lambda exc: page_errors.append(str(exc)))
    states: list[dict[str, Any]] = []
    result: dict[str, Any] = {"profile": profile, "size": spec["name"], "states": states, "errors": errors, "consoleErrors": console_errors, "pageErrors": page_errors}

    def capture(state: str) -> None:
        if not wanted(only, state):
            return
        states.append(collect_state(page, size_dir / f"{state}.png", state, errors, spec["touch"]))

    try:
        page.add_init_script("window.VTN_TEST=true; window.VTN_SYNC_TURNS=true; window.VTN_NO_COACH=true;")
        page.goto(BASE_URL, wait_until="domcontentloaded", timeout=90000)
        # A document.write() used by the game's map-layout bootstrap can leave
        # readyState at "interactive" in Chromium even after the app is usable.
        # Wait for the actual title surface and game API instead of an overly
        # strict readyState check.
        wait_for(page, "document.readyState !== 'loading' && !!window.VTNGame && !!document.querySelector('#title-screen') && !document.querySelector('#title-screen').hidden", 15000)
        capture("title")
        if wanted(only, "title") and only and only.strip().lower() == "title":
            return result
        click_new_and_enter_world(page)
        capture("world")
        if only and not only.lower().startswith("modal-") and only.lower() != "battle" and only.lower() != "world":
            return result
        for act in MODALS:
            state = f"modal-{act}"
            if not wanted(only, state):
                continue
            try:
                # The game may show a transient status toast after entering the
                # world. It can intercept a nav click, so use a forced click if
                # it is still covering the control rather than failing the state.
                ensure_nav_action_visible(page, act)
                action = page.locator(f'#nav [data-act="{act}"]')
                action.evaluate("(el) => el.click()")
                wait_for(page, "document.querySelector('#overlay.open') && !!document.querySelector('#content')", 7000)
                capture(state)
            except Exception as exc:
                errors.append({"kind": "state", "state": state, "message": short_error(exc)})
                states.append({"state": state, "ok": False, "error": short_error(exc)})
            finally:
                try:
                    if page.locator("#overlay.open").count() and page.locator("#close-modal").is_visible():
                        page.locator("#close-modal").evaluate("(el) => el.click()")
                        wait_for(page, "!document.querySelector('#overlay.open')", 4000)
                except Exception as exc:
                    errors.append({"kind": "close", "state": state, "message": short_error(exc)})
        if wanted(only, "battle"):
            try:
                open_battle(page)
                capture("battle")
            except Exception as exc:
                errors.append({"kind": "state", "state": "battle", "message": short_error(exc)})
                states.append({"state": "battle", "ok": False, "error": short_error(exc), "note": "BỎ QUA"})
    except Exception as exc:
        errors.append({"kind": "profile", "state": "setup", "message": short_error(exc)})
    finally:
        context.close()
    return result


def issue_key(item: dict[str, Any]) -> list[tuple[str, str]]:
    metrics = item.get("metrics") or {}
    result: list[tuple[str, str]] = []
    if metrics.get("overflowX"):
        result.append(("overflowX", "document"))
    if metrics.get("outside"):
        result.extend(("outside-viewport", x["selector"]) for x in metrics["outside"])
    if metrics.get("smallTargets"):
        result.extend(("small-touch-target", x["selector"]) for x in metrics["smallTargets"])
    if metrics.get("tinyText"):
        result.extend(("font-size<11px", x["selector"]) for x in metrics["tinyText"])
    if metrics.get("clippedText"):
        result.extend(("clipped-text", x["selector"]) for x in metrics["clippedText"])
    if metrics.get("ellipsis"):
        result.extend(("ellipsis-truncated", x["selector"]) for x in metrics["ellipsis"])
    if metrics.get("overlaps"):
        result.extend(("clickable-overlap", f"{x['a']} + {x['b']}") for x in metrics["overlaps"])
    if metrics.get("panelOverlaps"):
        result.extend(("panel-overlap", f"{x['a']} + {x['b']}") for x in metrics["panelOverlaps"])
    if metrics.get("modalOverflow"):
        result.append(("modal-overflow", ".modal"))
    return result


def write_reports(report: dict[str, Any], out_root: Path) -> None:
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    findings: dict[tuple[str, str], list[str]] = {}
    captured = 0
    failed = 0
    for run in report["runs"]:
        for state in run["states"]:
            if state.get("ok"):
                captured += 1
                for key in issue_key(state):
                    findings.setdefault(key, []).append(f"{run['profile']}/{run['size']}/{state['state']}")
            else:
                failed += 1
    lines = [
        "# Báo cáo kiểm thử UI Tàn Nguyệt",
        "",
        f"- Thời điểm: `{report['finishedAt']}`",
        f"- Ảnh chụp thành công: **{captured}**; trạng thái lỗi/bỏ qua: **{failed}**.",
        f"- Profile: `{', '.join(report['profiles'])}`",
        "",
        "## Tổng hợp cảnh báo đo được",
        "",
    ]
    if findings:
        lines += ["| Nhóm lỗi | Selector | Số lần | Ví dụ trạng thái |", "|---|---|---:|---|"]
        for (kind, selector), locations in sorted(findings.items()):
            lines.append(f"| `{kind}` | `{selector}` | {len(locations)} | `{locations[0]}` |")
    else:
        lines.append("Không có cảnh báo hình học/chữ nào được đo thấy trong các trạng thái đã chụp.")
    lines += ["", "## Trạng thái", "", "| Profile | Kích thước | State | Kết quả |", "|---|---|---|---|"]
    for run in report["runs"]:
        for state in run["states"]:
            mark = "OK" if state.get("ok") else "LỖI/BỎ QUA"
            lines.append(f"| {run['profile']} | {run['size']} | `{state['state']}` | {mark} |")
    if report.get("errors"):
        lines += ["", "## Lỗi console/pageerror và lỗi chạy", ""]
        for error in report["errors"]:
            lines.append(f"- `{error['kind']}` {error.get('state', '')}: {error['message']}")
    (out_root / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    args = parse_args()
    selected_profiles = list(PROFILES) if args.profile == "all" else [args.profile]
    if args.size and not re.fullmatch(r"\d+x\d+", args.size):
        print("--size phải có dạng WxH, ví dụ 390x844", file=sys.stderr)
        return 2
    out_root = Path(args.out).resolve()
    server = None
    report: dict[str, Any] = {
        "profiles": selected_profiles,
        "startedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "runs": [],
        "errors": [],
    }
    try:
        server = ensure_server()
        with sync_playwright() as playwright:
            # Một số bản Playwright Python có Chromium thường nhưng thiếu
            # gói chrome-headless-shell. Dùng executable Chromium đã cài sẵn
            # thay vì tải/cài thêm browser.
            browser = playwright.chromium.launch(headless=True, executable_path=chromium_executable(playwright))
            for profile in selected_profiles:
                specs = PROFILES[profile]
                if args.size:
                    specs = [x for x in specs if x["name"] == args.size]
                    if not specs:
                        report["errors"].append({"kind": "argument", "message": f"Kích thước {args.size} không thuộc profile {profile}."})
                        continue
                for spec in specs:
                    print(f"[{profile}/{spec['name']}] đang chạy...", flush=True)
                    run = run_size(browser, profile, spec, out_root, args.only)
                    report["runs"].append(run)
                    report["errors"].extend(run.get("errors", []))
                    report["errors"].extend({"kind": "console", "state": f"{profile}/{spec['name']}", "message": x} for x in run.get("consoleErrors", []))
                    report["errors"].extend({"kind": "pageerror", "state": f"{profile}/{spec['name']}", "message": x} for x in run.get("pageErrors", []))
            browser.close()
    except Exception as exc:
        report["errors"].append({"kind": "runner", "message": short_error(exc)})
        print(f"Lỗi runner: {short_error(exc)}", file=sys.stderr)
    finally:
        report["finishedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        write_reports(report, out_root)
        if server:
            server.terminate()
    for run in report["runs"]:
        good = sum(1 for x in run["states"] if x.get("ok"))
        print(f"  {run['profile']}/{run['size']}: {good}/{len(run['states'])} state OK")
    print(f"Báo cáo: {out_root / 'report.md'}")
    return 0 if not any(e.get("kind") == "runner" for e in report["errors"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
