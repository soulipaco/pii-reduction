"""Build the README's figures from the repository itself.

    python docs/brand/build.py            # charts and diagram (SVG, no extra dependency)
    python docs/brand/build.py --hero     # also the hero and social preview (needs Pillow)

Every number drawn here is read from ``configs/benchmark_gates.yaml``, so a figure
can never disagree with the gates CI enforces. The illustrations under
``docs/brand/illustration-*.webp`` were drawn by an image model (through Codex) and
contain no text; every word in the hero is set here, in code.

Fonts: the hero is set in Segoe UI and Consolas (Windows). On another system pass
``--font-dir`` with equivalents (any sans and mono TTF with the same file names).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
GATES = ROOT / "configs" / "benchmark_gates.yaml"
IMG = ROOT / "docs" / "img"
BRAND = ROOT / "docs" / "brand"

THEMES = {
    "light": {
        "bg": "#f7f5f0", "card": "#ffffff", "ink": "#1e2a32", "muted": "#5b6670",
        "line": "#d9d4c7", "base": "#9aa3ab", "accent": "#2f7d6d", "accent_soft": "#dcebe6",
        "kept": "#1f5f8b", "kept_soft": "#dde8f1", "removed": "#b4532a", "removed_soft": "#f6e1d6",
    },
    "dark": {
        "bg": "#0d1117", "card": "#161b22", "ink": "#e6edf3", "muted": "#9aa7b4",
        "line": "#30363d", "base": "#6e7781", "accent": "#3fa08c", "accent_soft": "#173b34",
        "kept": "#6ea8d8", "kept_soft": "#16293a", "removed": "#e08a62", "removed_soft": "#3a2117",
    },
}

SANS = "Segoe UI, -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Consolas, Menlo, monospace"


def gate_values() -> dict[str, dict[str, float]]:
    data = yaml.safe_load(GATES.read_text(encoding="utf-8"))
    out: dict[str, dict[str, float]] = {}
    for chain, gate_set in data["gate_sets"].items():
        gates = gate_set["gates"] if isinstance(gate_set, dict) else gate_set
        out[chain] = {g["name"]: g.get("min", g.get("max")) for g in gates}
    out["_measured"] = data["measured"]  # type: ignore[assignment]
    return out


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# --------------------------------------------------------------------------- results


def results_svg(theme: str) -> str:
    t = THEMES[theme]
    v = gate_values()
    det, hyb = v["deterministic_only"], v["deterministic_presidio"]
    rows = [
        ("Strict F1", "higher is better", "overall_strict_f1"),
        ("Clean documents", "no full PII value survives · higher is better", "document_clean_rate"),
        ("Leakage rate", "PII values surviving whole · lower is better", "leakage_rate"),
        ("Over-redaction", "protected non-PII tokens changed · lower is better", "over_redaction_rate"),
    ]
    w, left, bar_w, row_h = 880, 250, 520, 64
    top = 92
    h = top + row_h * len(rows) + 40
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="Benchmark results for the two provider chains">',
        f'<rect width="{w}" height="{h}" rx="14" fill="{t["card"]}" stroke="{t["line"]}"/>',
        f'<text x="32" y="44" font-family="{SANS}" font-size="20" font-weight="600" fill="{t["ink"]}">'
        "Adding NER: what changes</text>",
        f'<text x="32" y="70" font-family="{SANS}" font-size="13.5" fill="{t["muted"]}">'
        "Locked regression gates on the committed synthetic corpus: 102 documents, 180 entities, "
        "English, German and Greek</text>",
    ]
    lx = w - 32
    p.append(
        f'<g font-family="{SANS}" font-size="13" fill="{t["ink"]}">'
        f'<rect x="{lx - 330}" y="28" width="12" height="12" rx="3" fill="{t["base"]}"/>'
        f'<text x="{lx - 312}" y="39">deterministic only</text>'
        f'<rect x="{lx - 176}" y="28" width="12" height="12" rx="3" fill="{t["accent"]}"/>'
        f'<text x="{lx - 158}" y="39">+ Presidio NER</text></g>'
    )
    for i, (label, hint, key) in enumerate(rows):
        y = top + i * row_h
        p.append(
            f'<text x="32" y="{y + 20}" font-family="{SANS}" font-size="15" font-weight="600" '
            f'fill="{t["ink"]}">{esc(label)}</text>'
            f'<text x="32" y="{y + 40}" font-family="{SANS}" font-size="12.5" fill="{t["muted"]}">{hint}</text>'
        )
        for j, (chain, colour) in enumerate(((det, t["base"]), (hyb, t["accent"]))):
            val = float(chain[key])
            by = y + 6 + j * 22
            p.append(f'<rect x="{left}" y="{by}" width="{bar_w}" height="16" rx="4" fill="{t["line"]}" opacity="0.45"/>')
            if val > 0:
                p.append(f'<rect x="{left}" y="{by}" width="{max(bar_w * val, 4):.1f}" height="16" rx="4" fill="{colour}"/>')
            p.append(
                f'<text x="{left + bar_w + 14}" y="{by + 13}" font-family="{MONO}" font-size="14" '
                f'fill="{t["ink"]}">{val:.3f}</text>'
            )
    p.append(
        f'<text x="32" y="{h - 16}" font-family="{SANS}" font-size="12" fill="{t["muted"]}">'
        "Source: configs/benchmark_gates.yaml. CI fails if any of these numbers gets worse.</text>"
    )
    p.append("</svg>")
    return "\n".join(p)


# --------------------------------------------------------------------------- diagram


def box(p, t, x, y, w, h, title, sub, *, fill=None, stroke=None, title_col=None):
    p.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill or t["card"]}" '
        f'stroke="{stroke or t["line"]}" stroke-width="1.5"/>'
    )
    p.append(
        f'<text x="{x + w / 2}" y="{y + 28}" text-anchor="middle" font-family="{SANS}" font-size="15" '
        f'font-weight="600" fill="{title_col or t["ink"]}">{esc(title)}</text>'
    )
    for k, line in enumerate(sub):
        p.append(
            f'<text x="{x + w / 2}" y="{y + 50 + k * 17}" text-anchor="middle" font-family="{SANS}" '
            f'font-size="12.5" fill="{t["muted"]}">{esc(line)}</text>'
        )


def arrow(p, t, x1, y1, x2, y2, colour=None, dashed=False):
    c = colour or t["muted"]
    dash = ' stroke-dasharray="5 5"' if dashed else ""
    p.append(f'<path d="M{x1},{y1} L{x2},{y2}" stroke="{c}" stroke-width="1.8" fill="none"{dash}/>')
    # arrow head pointing along the segment (horizontal or vertical only)
    if y1 == y2:
        s = 1 if x2 > x1 else -1
        p.append(f'<path d="M{x2},{y2} l{-8 * s},-5 l0,10 z" fill="{c}"/>')
    else:
        s = 1 if y2 > y1 else -1
        p.append(f'<path d="M{x2},{y2} l-5,{-8 * s} l10,0 z" fill="{c}"/>')


def diagram_svg(theme: str) -> str:
    t = THEMES[theme]
    w, h = 1200, 400
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        'aria-label="How a cell is reduced: the parser splits structure from content; only content reaches '
        'the detectors; the cell is rebuilt byte-exact outside the reduced spans">',
        f'<rect width="{w}" height="{h}" rx="16" fill="{t["bg"]}"/>',
    ]
    bw, bh, gap = 146, 92, 22
    y = 160
    xs = [24 + i * (bw + gap) for i in range(6)]
    box(p, t, xs[0], y, bw, bh, "Source column", ["CSV · Parquet", "Unity Catalog"])
    box(p, t, xs[1], y, bw, bh, "Parser", ["splits each cell into", "structure and content"],
        stroke=t["kept"], title_col=t["kept"])
    box(p, t, xs[2], y, bw, bh, "Language", ["resolved from the", "content only"])
    box(p, t, xs[3], y, bw, bh, "Detect", ["deterministic + NER,", "routed per language"])
    box(p, t, xs[4], y, bw, bh, "Reconcile", ["overlaps, thresholds,", "identifier guard"])
    box(p, t, xs[5], y, bw, bh, "Reduce", ["redact · mask ·", "pseudonymize"],
        fill=t["accent_soft"], stroke=t["accent"], title_col=t["accent"])
    for i in range(5):
        arrow(p, t, xs[i] + bw, y + bh / 2, xs[i + 1] - 4, y + bh / 2)

    # reconstruct, at the right
    rx = xs[5] + bw + gap
    rw = w - rx - 24
    box(p, t, rx, y, rw, bh, "Reconstruct", ["byte-exact outside", "the reduced spans"],
        stroke=t["ink"])
    arrow(p, t, xs[5] + bw, y + bh / 2, rx - 4, y + bh / 2)

    # structure bypass lane, above
    lane_y = 64
    p.append(
        f'<rect x="{xs[1]}" y="{lane_y - 30}" width="{xs[5] + bw - xs[1]}" height="60" rx="12" '
        f'fill="{t["kept_soft"]}" stroke="{t["kept"]}" stroke-width="1.2" stroke-dasharray="6 5"/>'
    )
    p.append(
        f'<text x="{(xs[1] + xs[5] + bw) / 2}" y="{lane_y - 3}" text-anchor="middle" font-family="{SANS}" '
        f'font-size="15" font-weight="600" fill="{t["kept"]}">Structure is never shown to a detector</text>'
    )
    p.append(
        f'<text x="{(xs[1] + xs[5] + bw) / 2}" y="{lane_y + 17}" text-anchor="middle" font-family="{SANS}" '
        f'font-size="12.5" fill="{t["muted"]}">timestamps · speaker labels · headers: preserved untouched</text>'
    )
    arrow(p, t, xs[1] + bw / 2, y - 2, xs[1] + bw / 2, lane_y + 34, colour=t["kept"])
    p.append(
        f'<path d="M{xs[5] + bw},{lane_y} L{rx + rw / 2},{lane_y} L{rx + rw / 2},{y - 4}" '
        f'stroke="{t["kept"]}" stroke-width="1.8" fill="none"/>'
    )
    p.append(f'<path d="M{rx + rw / 2},{y - 4} l-5,-8 l10,0 z" fill="{t["kept"]}"/>')

    # outputs, below Reconstruct: a fork into two boxes
    oy, ow = 318, 236
    cx = rx + rw / 2
    outs = [
        (rx + rw - ow, "Reduced column", "written beside the original"),
        (rx + rw - 2 * ow - 22, "Audit + run metrics", "metadata only, never text"),
    ]
    fork_y = oy - 24
    p.append(f'<path d="M{cx},{y + bh} L{cx},{fork_y}" stroke="{t["muted"]}" stroke-width="1.8" fill="none"/>')
    left_c = outs[1][0] + ow / 2
    right_c = outs[0][0] + ow / 2
    p.append(f'<path d="M{left_c},{fork_y} L{right_c},{fork_y}" stroke="{t["muted"]}" stroke-width="1.8" fill="none"/>')
    for ox, title, sub in outs:
        arrow(p, t, ox + ow / 2, fork_y, ox + ow / 2, oy - 4)
        p.append(
            f'<rect x="{ox}" y="{oy}" width="{ow}" height="58" rx="10" fill="{t["card"]}" stroke="{t["line"]}" stroke-width="1.5"/>'
            f'<text x="{ox + 16}" y="{oy + 24}" font-family="{SANS}" font-size="14" font-weight="600" fill="{t["ink"]}">{title}</text>'
            f'<text x="{ox + 16}" y="{oy + 44}" font-family="{SANS}" font-size="12.5" fill="{t["muted"]}">{sub}</text>'
        )
    # the evaluation note, bottom-left
    p.append(
        f'<rect x="{xs[0]}" y="{oy}" width="{xs[2] + bw - xs[0]}" height="58" rx="10" fill="{t["accent_soft"]}"/>'
        f'<text x="{xs[0] + 16}" y="{oy + 24}" font-family="{SANS}" font-size="14" font-weight="600" fill="{t["accent"]}">'
        "56 regression gates</text>"
        f'<text x="{xs[0] + 16}" y="{oy + 44}" font-family="{SANS}" font-size="12.5" fill="{t["muted"]}">'
        "score every output, over three corpora, in CI</text>"
    )
    p.append("</svg>")
    return "\n".join(p)


# --------------------------------------------------------------------------- hero


EXAMPLE = [
    # (segments) — each segment is (text, kind); kind: None, "kept", "removed", "token"
    # From the committed synthetic corpus (tests/fixtures/corpus, seed 42), as in the README.
    [("Please email ", None), ("James Whitfield", "removed"), (" at ", None),
     ("maria.rossi@example.net", "removed")],
    [("about ticket ", None), ("INC00100000", "kept"), (".", None)],
]
EXAMPLE_AFTER = [
    [("Please email ", None), ("<PERSON>", "token"), (" at ", None), ("<EMAIL>", "token")],
    [("about ticket ", None), ("INC00100000", "kept"), (".", None)],
]
TRANSCRIPT = [  # the README's second example, wrapped after the first sentence
    [("2026-04-03 09:15:13 - Guest:", "kept"), (" Hi, I'm ", None), ("Aisha Bello", "removed"), (".", None)],
    [("Please call me on ", None), ("+1 202 555 0142", "removed"), (".", None)],
]
TRANSCRIPT_AFTER = [
    [("2026-04-03 09:15:13 - Guest:", "kept"), (" Hi, I'm ", None), ("<PERSON>", "token"), (".", None)],
    [("Please call me on ", None), ("<PHONE>", "token"), (".", None)],
]


def build_hero(font_dir: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    def font(name: str, size: int) -> ImageFont.FreeTypeFont:
        return ImageFont.truetype(str(font_dir / name), size)

    for theme in ("light", "dark"):
        t = THEMES[theme]
        W, H = 2560, 1120
        im = Image.new("RGB", (W, H), t["bg"])
        ill = Image.open(BRAND / f"illustration-{theme}.webp").convert("RGB")
        side = H - 80
        ill = ill.resize((side, side), Image.LANCZOS)
        im.paste(ill, (40, 40))
        d = ImageDraw.Draw(im)

        x0 = side + 120
        title = font("seguisb.ttf", 92)
        d.text((x0, 120), "PII reduction", font=title, fill=t["ink"])
        d.text((x0, 238), "for Databricks text columns", font=font("segoeui.ttf", 50), fill=t["muted"])

        mono = font("consola.ttf", 37)
        label = font("seguisb.ttf", 30)

        def line(y: int, segs, x: int = x0 + 40) -> None:
            for text, kind in segs:
                w = d.textlength(text, font=mono)
                if kind == "removed":
                    d.rounded_rectangle((x - 4, y - 6, x + w + 4, y + 48), 8, fill=t["removed_soft"])
                    d.text((x, y), text, font=mono, fill=t["removed"])
                elif kind == "token":
                    d.rounded_rectangle((x - 4, y - 6, x + w + 4, y + 48), 8, fill=t["accent"])
                    d.text((x, y), text, font=mono, fill="#ffffff")
                elif kind == "kept":
                    d.rounded_rectangle((x - 4, y - 6, x + w + 4, y + 48), 8, fill=t["kept_soft"])
                    d.text((x, y), text, font=mono, fill=t["kept"])
                else:
                    d.text((x, y), text, font=mono, fill=t["ink"])
                x += w

        def card(y: int, head: str, rows, colour) -> int:
            h = 70 + len(rows) * 62
            d.rounded_rectangle((x0, y, W - 100, y + h), 22, fill=t["card"], outline=t["line"], width=3)
            d.text((x0 + 40, y + 22), head, font=label, fill=colour)
            for k, r in enumerate(rows):
                line(y + 74 + k * 62, r)
            return y + h

        y = 330
        y = card(y, "BEFORE", EXAMPLE + TRANSCRIPT, t["removed"]) + 34
        y = card(y, "AFTER", EXAMPLE_AFTER + TRANSCRIPT_AFTER, t["accent"]) + 40

        small = font("segoeui.ttf", 30)
        lx = x0
        for colour, text in ((t["kept"], "kept: structure and identifiers"),
                             (t["accent"], "reduced: only the content")):
            d.rounded_rectangle((lx, y + 6, lx + 30, y + 36), 7, fill=colour)
            d.text((lx + 44, y), text, font=small, fill=t["muted"])
            lx += 44 + d.textlength(text, font=small) + 60

        im.save(BRAND / f"hero-{theme}.webp", "WEBP", quality=88, method=6)
        if theme == "light":
            sp = im.resize((1280, int(H * 1280 / W)), Image.LANCZOS)
            canvas = Image.new("RGB", (1280, 640), t["bg"])
            canvas.paste(sp, (0, (640 - sp.height) // 2))
            canvas.save(BRAND / "social-preview.png", optimize=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hero", action="store_true")
    ap.add_argument("--font-dir", type=Path, default=Path("C:/Windows/Fonts"))
    args = ap.parse_args()
    IMG.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        (IMG / f"results-{theme}.svg").write_text(results_svg(theme), encoding="utf-8")
        (IMG / f"how-it-works-{theme}.svg").write_text(diagram_svg(theme), encoding="utf-8")
    if args.hero:
        build_hero(args.font_dir)


if __name__ == "__main__":
    main()
