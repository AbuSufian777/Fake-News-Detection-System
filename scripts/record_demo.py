#!/usr/bin/env python3
"""Record the short demo GIF shown at the top of the README.

It drives a running app in headless Chromium and saves an animated GIF with
Pillow. Nothing is mocked: the server answers with the real pipeline.

Setup::

    pip install playwright pillow
    # Chromium must already be installed (or set CHROMIUM_PATH)
    python app.py &                       # or gunicorn on 127.0.0.1:5000
    python scripts/record_demo.py --demo-url "https://www.npr.org/..."

The first URL run hits the live web stage (trusted-outlet evidence). The second
run pastes an AI-style text so the transformer stage and the separate AI-text
panel are shown. The trail in the GIF is whatever the pipeline really ran.
"""

from __future__ import annotations

import argparse
import io
import os
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

DEFAULT_DEMO_URL = "https://www.npr.org/2026/12/17/g-s1-160040/eu-fines-tiktok"
SECOND_TEXT = (
    "Artificial intelligence has transformed the modern landscape of journalism. "
    "Furthermore, it is important to note that automated systems can process vast "
    "amounts of information quickly. Moreover, these technologies enable organizations "
    "to identify patterns in large datasets. In conclusion, the integration of AI into "
    "media workflows represents a pivotal development that underscores the need for "
    "comprehensive ethical guidelines."
)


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
    def __init__(self, width: int = 1100, height: int = 800) -> None:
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

    def type_in_chunks(self, page, locator, text: str, chunks: int = 5, duration_ms: int = 110) -> None:
        locator.click()
        locator.fill("")
        size = max(1, len(text) // chunks)
        for index in range(0, len(text), size):
            locator.type(text[index : index + size])
            self.snap(page, duration_ms)

    def wait_for_result(self, page, timeout_ms: int = 90000) -> None:
        page.wait_for_selector("h1.verdict", timeout=timeout_ms)
        page.wait_for_load_state("networkidle", timeout=15000)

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


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:5000")
    parser.add_argument("--demo-url", default=DEFAULT_DEMO_URL)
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

        # --- Run 1: paste a real article URL --------------------------------
        page.goto(args.base_url, wait_until="networkidle", timeout=30000)
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(900)
        recorder.snap(page, 1400)

        url_input = page.locator("#news_url")
        recorder.type_in_chunks(page, url_input, args.demo_url, chunks=5)
        page.wait_for_timeout(300)
        recorder.snap(page, 500)

        page.click("button[type=submit]")
        page.wait_for_timeout(350)
        recorder.snap(page, 900)
        recorder.wait_for_result(page)
        page.wait_for_timeout(500)
        recorder.snap(page, 2200)

        # Show evidence and trail, then open the first evidence link.
        evidence = page.locator(".evidence-list")
        if evidence.count() > 0:
            evidence.first.scroll_into_view_if_needed()
            page.wait_for_timeout(300)
            recorder.snap(page, 1400)
            # Prefer an outlet that normally renders for a plain browser.
            link = page.locator('.evidence-list a[href*="npr.org"]')
            if link.count() == 0:
                link = page.locator(".evidence-list a")
            try:
                with context.expect_page(timeout=12000) as popup_info:
                    link.first.click()
                popup = popup_info.value
                popup.wait_for_load_state("domcontentloaded", timeout=15000)
                popup.set_viewport_size({"width": recorder.width, "height": recorder.height})
                popup.wait_for_timeout(1500)
                body = popup.locator("body").inner_text(timeout=3000)
                if "Verifying the device" in body or "Just a moment" in body:
                    print("Skipping blocked evidence page in the GIF")
                else:
                    recorder.snap(popup, 1800)
                popup.close()
            except PlaywrightError as exc:
                print(f"Evidence page did not open, keeping the result frame: {exc}")
        trail = page.locator(".trail-list")
        if trail.count() > 0:
            trail.first.scroll_into_view_if_needed()
            page.wait_for_timeout(300)
            recorder.snap(page, 1600)

        # --- Run 2: paste AI-style text ------------------------------------
        page.goto(args.base_url, wait_until="networkidle", timeout=30000)
        page.click('.tab-btn[data-mode="text"]')
        page.wait_for_timeout(250)
        recorder.snap(page, 600)
        text_area = page.locator("#news_text")
        recorder.type_in_chunks(page, text_area, SECOND_TEXT, chunks=4, duration_ms=150)
        page.wait_for_timeout(300)
        recorder.snap(page, 500)

        page.click("button[type=submit]")
        page.wait_for_timeout(350)
        recorder.snap(page, 900)
        recorder.wait_for_result(page)
        page.wait_for_timeout(500)
        recorder.snap(page, 2200)

        ai_panel = page.locator(".ai-panel")
        if ai_panel.count() > 0:
            ai_panel.first.scroll_into_view_if_needed()
            page.wait_for_timeout(300)
            recorder.snap(page, 1800)
        trail = page.locator(".trail-list")
        if trail.count() > 0:
            trail.first.scroll_into_view_if_needed()
            page.wait_for_timeout(300)
            recorder.snap(page, 1800)

        browser.close()

    recorder.save(args.out, colors=args.colors)
    total_ms = sum(duration for _, duration in recorder.frames)
    size_kb = args.out.stat().st_size // 1024
    print(f"Wrote {args.out} ({len(recorder.frames)} frames, {total_ms / 1000:.1f}s, {size_kb} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
