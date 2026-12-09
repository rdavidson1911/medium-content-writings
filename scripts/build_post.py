"""Build Drill (default) post: chart PNG + Medium import HTML + ROI check.

Usage:
  python scripts/build_post.py
  python scripts/build_post.py --post posts/2026-12-02-drill-not-hammer

Medium Import strips bare `$`+digit sequences (treats them like template vars).
Import HTML therefore uses &#36; for currency and embeds a real <img> for the chart.
"""
from __future__ import annotations

import argparse
import html
import re
import runpy
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEFAULT_POST = REPO / "posts" / "2026-12-02-drill-not-hammer"
# Absolute URL so Medium's crawler can fetch the chart (relative paths fail Import).
CHART_IMG_URL = (
    "https://rdavidson1911.github.io/medium-content-writings/"
    "assets/cursor-roi-both-tools.png"
)
CHART_ALT = (
    "Both tools side by side: Cursor break-even hours at USD 15 and USD 30 per hour; "
    "headset cost per shift at month 1, 6 months, and end of 2-year warranty"
)


def strip_frontmatter(text: str) -> tuple[dict[str, str], str]:
    meta: dict[str, str] = {}
    if not text.startswith("---"):
        return meta, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return meta, text
    for line in parts[1].splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta, parts[2].lstrip("\n")


def import_safe_currency(text: str) -> str:
    """Replace ASCII $ with HTML entity so Medium Import keeps the digits."""
    return text.replace("$", "&#36;")


def md_inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    text = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        r'<a href="\2">\1</a>',
        text,
    )
    return import_safe_currency(text)


def chart_figure_html() -> str:
    return (
        "<figure>"
        f'<img src="{html.escape(CHART_IMG_URL, quote=True)}" '
        f'alt="{html.escape(CHART_ALT, quote=True)}" '
        'width="1200" height="560"/>'
        "<figcaption>Both tools, side by side — investment, not expense "
        "(20 shifts/month model for headset).</figcaption>"
        "</figure>"
    )


def md_to_article_html(body: str) -> str:
    lines = body.splitlines()
    out: list[str] = []
    in_list = False
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("![") and "](" in line:
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(chart_figure_html())
            i += 1
            continue
        if line.startswith("# "):
            if in_list:
                out.append("</ul>")
                in_list = False
            i += 1
            continue
        if line.startswith("## "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<h2>{md_inline(line[3:].strip())}</h2>")
            i += 1
            continue
        if line.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{md_inline(line[2:].strip())}</li>")
            i += 1
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        if not line.strip():
            i += 1
            continue
        if line.startswith("*") and line.endswith("*") and not line.startswith("**"):
            out.append(f"<p><em>{md_inline(line.strip('*').strip())}</em></p>")
        else:
            out.append(f"<p>{md_inline(line)}</p>")
        i += 1
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def write_import_html(post: Path, meta: dict[str, str], body_html: str) -> list[Path]:
    title = meta.get(
        "title",
        "The Drill, Not the Hammer: Why I Pay $60 a Month for an AI Tool",
    )
    description = meta.get(
        "description",
        "An investment, not an expense — why I pay $60 a month for Cursor.",
    )
    safe_title = import_safe_currency(html.escape(title))
    safe_desc = import_safe_currency(html.escape(description))
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>{safe_title}</title>
<meta name="description" content="{safe_desc}"/>
</head>
<body>
<article>
<h1>{safe_title}</h1>
{body_html}
</article>
</body>
</html>
"""
    written: list[Path] = []
    targets = [
        REPO / "index.html",
        REPO / "site" / "index.html",
        REPO / "2026-12-02-drill-not-hammer-import.html",
        post / "import.html",
    ]
    for target in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(doc, encoding="utf-8")
        written.append(target)
        print("wrote", target.relative_to(REPO))
    src_png = post / "assets" / "cursor-roi-both-tools.png"
    root_png = REPO / "assets" / "cursor-roi-both-tools.png"
    root_png.parent.mkdir(parents=True, exist_ok=True)
    root_png.write_bytes(src_png.read_bytes())
    written.append(root_png)
    print("wrote", root_png.relative_to(REPO))
    return written


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--post",
        type=Path,
        default=DEFAULT_POST,
        help="Post directory containing article.md and roi_assumptions.yaml",
    )
    args = parser.parse_args()
    post = args.post if args.post.is_absolute() else (REPO / args.post)
    post = post.resolve()
    article = post / "article.md"
    if not article.is_file():
        print(f"FAIL: missing {article}", file=sys.stderr)
        raise SystemExit(1)

    chart_script = post / "assets" / "_make_roi_chart.py"
    runpy.run_path(str(chart_script), run_name="__main__")

    meta, body = strip_frontmatter(article.read_text(encoding="utf-8"))
    body_html = md_to_article_html(body)
    written = write_import_html(post, meta, body_html)

    checker = post / "assets" / "check_roi_numbers.py"
    result = subprocess.run([sys.executable, str(checker)], check=False)
    if result.returncode != 0:
        raise SystemExit(result.returncode)

    print("\nStage for git commit:")
    for p in sorted({post.relative_to(REPO), *(w.relative_to(REPO) for w in written)}):
        print(f"  {p}")
    print(
        "\nSECURITY: before git commit, YubiKey SK signing is required "
        "(scripts/require_yubikey_sign.ps1 / .githooks). "
        "Do NOT use commit.gpgsign=false or --no-gpg-sign."
    )
    print("DoD: signed why-focused commit as Robert Davidson, then git push origin main")


if __name__ == "__main__":
    main()
