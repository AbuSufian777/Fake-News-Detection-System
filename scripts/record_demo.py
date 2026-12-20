#!/usr/bin/env python3
"""Record the short demo GIF shown at the top of the README.

It drives a running app in headless Chromium and saves an animated GIF with
Pillow. Nothing is mocked: the server answers with the real pipeline. The
script uses the example buttons on the home page, so it needs no external URL
and works offline (with the local RoBERTa model cached).

Setup::

    pip install playwright pillow
    # Chromium must already be installed (or set CHROMIUM_PATH)
    FND_ENABLE_WEB_CHECK=false FND_OFFLINE=true python app.py &
    python scripts/record_demo.py --base-url http://127.0.0.1:5000
"""

from __future__ import annotations

import argparse
import io
import os
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright


def find_chromium() -> str | None:
    env_path = os.environ.get("CHROMIUM_PATH")
    if env_path and Path(env_path).is_file():
        return env_path
    for candidate in (
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/usr/bin/google-chrome",
    ):
        if Path(candidate).is_file():
            return candidate
    return None


class Recorder:
    def __init__(self, width: int = 1100, height: int = 820) -> None:
        self.width = width
        self.height = height
        self.frames: list[tuple[Image.Image, int]] = []

    def snap(self, page, duration_ms: int) -> None:
        png = page.screenshot(type="png")
        image = Image.open(io.BytesIO(png)).convert("RGB")
        ratio = 900 / image.width
        if ratio < 1:
            image = image.resize((900, round(image.height * ratio)), Image.LANCZOS)
        self.frames.append((image, duration_ms))

    def wait_for_result(self, page, timeout_ms: int = 120000) -> None:
        page.wait_for_selector("h1.verdict", timeout=timeout_ms)
        page.wait_for_load_state("networkidle", timeout=20000)

    def save(self, out: Path, colors: int = 128) -> None:
        if not self.frames:
            raise RuntimeError("No frames were recorded.")
        palette = [
            image.quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG)
            for image, _ in self.frames
        ]
        durations = [duration for _, duration in self.frames]
        out.parent.mkdir(parents=True, exist_ok=True)
        palette[0].save(
            out,
            save_all=True,
            append_images=palette[1:],
            duration=durations,
            loop=0,
            optimize=True,
            disposal=1,
        )


def run_sample(page, recorder: Recorder, chip: str) -> None:
    page.click('.tab-btn[data-mode="text"]')
    page.wait_for_timeout(250)
    recorder.snap(page, 500)
    page.click(f'.sample-chip[data-sample="{chip}"]')
    page.wait_for_timeout(350)
    recorder.snap(page, 800)
    page.click("#mainForm button[type=submit]")
    page.wait_for_timeout(400)
    recorder.snap(page, 900)
    recorder.wait_for_result(page)
    page.wait_for_timeout(500)
    recorder.snap(page, 2200)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:5000")
    parser.add_argument("--out", type=Path, default=Path("docs/demo.gif"))
    parser.add_argument("--colors", type=int, default=128)
    args = parser.parse_args(argv)

    chromium = find_chromium()
    recorder = Recorder()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=chromium,
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        context = browser.new_context(
            viewport={"width": recorder.width, "height": recorder.height},
            device_scale_factor=1,
        )
        page = context.new_page()

        # --- Run 1: viral hoax sample -------------------------------------
        page.goto(args.base_url, wait_until="networkidle", timeout=30000)
        page.wait_for_timeout(800)
        recorder.snap(page, 1500)
        run_sample(page, recorder, "hoax")

        for selector in (".analysis-grid", ".trail-list"):
            element = page.locator(selector)
            if element.count() > 0:
                element.first.scroll_into_view_if_needed()
                page.wait_for_timeout(300)
                recorder.snap(page, 1700)

        # --- Run 2: satire sample -----------------------------------------
        page.goto(args.base_url, wait_until="networkidle", timeout=30000)
        run_sample(page, recorder, "satire")
        copy_button = page.locator(".copy-btn")
        if copy_button.count() > 0:
            copy_button.first.scroll_into_view_if_needed()
            page.wait_for_timeout(300)
            recorder.snap(page, 1700)

        browser.close()

    recorder.save(args.out, colors=args.colors)
    total_ms = sum(duration for _, duration in recorder.frames)
    size_kb = args.out.stat().st_size // 1024
    print(f"Wrote {args.out} ({len(recorder.frames)} frames, {total_ms / 1000:.1f}s, {size_kb} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
