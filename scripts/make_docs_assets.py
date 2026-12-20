#!/usr/bin/env python3
"""Generate SVG charts for the README and docs from the latest results.

Reads ``benchmark/results.json`` and ``models/satire_metrics.json`` and writes
``docs/assets/benchmark-stages.svg`` and ``docs/assets/satire-eval.svg``.

    python scripts/make_docs_assets.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "docs" / "assets"
FONT = 'ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif'


def _stage_chart(results: dict) -> str:
    summary = results["summary"]
    stages = [
        ("web", "Live web check", "#2563eb"),
        ("transformer", "RoBERTa", "#7c3aed"),
        ("legacy", "TF-IDF fallback", "#0f766e"),
        ("pipeline", "Full pipeline", "#0b1220"),
    ]
    categories = [
        ("real", "Real news", "hits"),
        ("hoax", "Hoax", "hits"),
        ("satire", "Satire (not Fake)", "hits"),
    ]
    width, height = 960, 560
    left, right, top = 150, 112, 128
    plot_w = width - left - right
    row_h = 132
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" '
        'aria-labelledby="chart-title chart-desc">',
        '<title id="chart-title">Benchmark hits by stage and category</title>',
        '<desc id="chart-desc">Fresh 50-item benchmark results for web check, RoBERTa, '
        'TF-IDF fallback and full pipeline.</desc>',
        f'<rect width="{width}" height="{height}" rx="20" fill="#f8fafc"/>',
        f'<text x="32" y="42" font-family=\'{FONT}\' font-size="22" font-weight="800" '
        'fill="#0b1220">Fresh 50-item benchmark</text>',
        f'<text x="32" y="66" font-family=\'{FONT}\' font-size="13" fill="#5b6678">'
        f'{results["generated_at"]} · web check '
        f'{"enabled" if results["web_enabled"] else "disabled"} · live search results vary by day</text>',
    ]
    # Legend
    x_legend = 32
    for _key, label, color in stages:
        parts.append(f'<circle cx="{x_legend}" cy="92" r="6" fill="{color}"/>')
        parts.append(
            f'<text x="{x_legend + 12}" y="96" font-family=\'{FONT}\' font-size="12.5" '
            f'fill="#334155">{label}</text>'
        )
        x_legend += 32 + int(len(label) * 7.2)

    # Grid and x ticks
    plot_top = top
    plot_bottom = height - 64
    for pct in (0, 25, 50, 75, 100):
        x = left + plot_w * pct / 100
        parts.append(
            f'<line x1="{x:.1f}" y1="{plot_top - 10}" x2="{x:.1f}" y2="{plot_bottom}" '
            'stroke="#e2e8f0" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="{plot_bottom + 22}" text-anchor="middle" '
            f'font-family=\'{FONT}\' font-size="11.5" fill="#5b6678">{pct}%</text>'
        )

    for c_index, (cat_key, cat_label, _) in enumerate(categories):
        base_y = top + c_index * row_h
        total = max(1, summary["pipeline"][cat_key]["total"])
        parts.append(
            f'<text x="{left - 14}" y="{base_y + 62}" text-anchor="end" '
            f'font-family=\'{FONT}\' font-size="14" font-weight="700" fill="#0b1220">{cat_label}</text>'
        )
        parts.append(
            f'<text x="{left - 14}" y="{base_y + 80}" text-anchor="end" '
            f'font-family=\'{FONT}\' font-size="11.5" fill="#5b6678">n = {total}</text>'
        )
        for s_index, (stage_key, _label, color) in enumerate(stages):
            row = summary[stage_key][cat_key]
            hits = row["hits"]
            pct = 100.0 * hits / total
            y = base_y + s_index * 21
            bar_w = max(2.0, plot_w * pct / 100)
            parts.append(
                f'<rect x="{left}" y="{y}" width="{plot_w}" height="15" rx="4" fill="#eef2f7"/>'
            )
            parts.append(
                f'<rect x="{left}" y="{y}" width="{bar_w:.1f}" height="15" rx="4" fill="{color}"/>'
            )
            parts.append(
                f'<text x="{left + bar_w + 8:.1f}" y="{y + 12}" font-family=\'{FONT}\' '
                f'font-size="11.5" font-weight="700" fill="#334155">{hits}/{total} ({pct:.0f}%)</text>'
            )

    parts.append(
        f'<text x="32" y="{height - 22}" font-family=\'{FONT}\' font-size="11.5" fill="#5b6678">'
        'Scoring: Real hit = Real; Hoax hit = Fake; Satire hit = not Fake. '
        'Full pipeline uses the System 1 satire gate before truth search.</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def _satire_chart(metrics: dict) -> str:
    heldout = metrics["heldout_domain_test"]
    headline = metrics["headline_test"]
    names = [("precision", "Precision"), ("recall", "Recall"), ("f1", "F1")]
    width, height = 900, 430
    left, right, top = 92, 60, 128
    plot_w = width - left - right
    plot_h = 190
    max_val = 1.0
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" '
        'aria-labelledby="sat-title sat-desc">',
        '<title id="sat-title">Satire classifier evaluation</title>',
        '<desc id="sat-desc">Precision, recall and F1 on the 24-item held-out set and the '
        '2,862-item Onion/HuffPost headline test split.</desc>',
        f'<rect width="{width}" height="{height}" rx="20" fill="#f8fafc"/>',
        f'<text x="32" y="42" font-family=\'{FONT}\' font-size="22" font-weight="800" '
        'fill="#0b1220">Satire gate: precision-first trade-off</text>',
        f'<text x="32" y="66" font-family=\'{FONT}\' font-size="13" fill="#5b6678">'
        f'TF-IDF logistic regression · threshold {metrics.get("threshold_chosen_on_validation", 0.49):.3f} '
        'chosen on validation only · held-out set never used in training</text>',
    ]
    legend = [("Held-out in-domain (24 items)", "#1d4ed8"), ("Onion/HuffPost headline test (2,862 items)", "#0f766e")]
    x_leg = 32
    for label, color in legend:
        parts.append(f'<rect x="{x_leg}" y="82" width="12" height="12" rx="3" fill="{color}"/>')
        parts.append(
            f'<text x="{x_leg + 18}" y="93" font-family=\'{FONT}\' font-size="12.5" '
            f'fill="#334155">{label}</text>'
        )
        x_leg += 28 + int(len(label) * 7.2)

    # Grid
    for tick in (0.0, 0.25, 0.5, 0.75, 1.0):
        y = top + plot_h - plot_h * tick / max_val
        parts.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" '
            'stroke="#e2e8f0" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{left - 12}" y="{y + 4:.1f}" text-anchor="end" font-family=\'{FONT}\' '
            f'font-size="11.5" fill="#5b6678">{tick:.2f}</text>'
        )

    group_w = plot_w / len(names)
    bar_w = 90
    for index, (key, label) in enumerate(names):
        cx = left + group_w * (index + 0.5)
        for offset, (source, color) in enumerate(((heldout, "#1d4ed8"), (headline, "#0f766e"))):
            value = float(source[key])
            bar_h = plot_h * value / max_val
            x = cx - bar_w - 4 if offset == 0 else cx + 4
            y = top + plot_h - bar_h
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w}" height="{bar_h:.1f}" '
                f'rx="7" fill="{color}"/>'
            )
            parts.append(
                f'<text x="{x + bar_w / 2:.1f}" y="{y - 8:.1f}" text-anchor="middle" '
                f'font-family=\'{FONT}\' font-size="13" font-weight="800" fill="#0b1220">{value:.3f}</text>'
            )
        parts.append(
            f'<text x="{cx:.1f}" y="{top + plot_h + 26}" text-anchor="middle" '
            f'font-family=\'{FONT}\' font-size="13" font-weight="700" fill="#334155">{label}</text>'
        )
    parts.append(
        f'<text x="32" y="{height - 34}" font-family=\'{FONT}\' font-size="11.5" fill="#5b6678">'
        f'Generic cues alone scored 0.000 F1 on held-out. Held-out confusion: '
        f'TP {heldout["tp"]} · FP {heldout["fp"]} · TN {heldout["tn"]} · FN {heldout["fn"]}. '
        'High precision keeps real news out of the satire label.</text>'
    )
    parts.append(
        f'<text x="32" y="{height - 16}" font-family=\'{FONT}\' font-size="11.5" fill="#5b6678">'
        'Small sets and a single training run: treat these as sanity checks, not general accuracy claims.</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def main() -> int:
    ASSETS.mkdir(parents=True, exist_ok=True)
    results = json.loads((ROOT / "benchmark" / "results.json").read_text(encoding="utf-8"))
    metrics = json.loads((ROOT / "models" / "satire_metrics.json").read_text(encoding="utf-8"))
    (ASSETS / "benchmark-stages.svg").write_text(_stage_chart(results), encoding="utf-8")
    (ASSETS / "satire-eval.svg").write_text(_satire_chart(metrics), encoding="utf-8")
    print("Wrote docs/assets/benchmark-stages.svg and docs/assets/satire-eval.svg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
