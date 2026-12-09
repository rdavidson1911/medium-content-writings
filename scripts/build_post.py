"""Build Drill (default) post: chart PNG + Medium import HTML + ROI check.

Usage:
  python scripts/build_post.py
  python scripts/build_post.py --post posts/2026-12-02-drill-not-hammer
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


def md_inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    text = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        r'<a href="\2">\1</a>',
        text,
    )
    return text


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
            out.append(
                "<p><em>[Chart image: Both tools side by side — "
                "upload assets/cursor-roi-both-tools.png in Medium]</em></p>"
            )
            i += 1
            continue
        if line.startswith("# "):
            if in_list:
                out.append("</ul>")
                in_list = False
            # H1 already in template from title; skip duplicate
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
    # Preserve literal $60 in title/meta (never strip)
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}"/>
</head>
<body>
<article>
<h1>{html.escape(title)}</h1>
{body_html}
</article>
</body>
</html>
"""
    # html.escape would turn $ into $ (fine) — but we must not lose $60
    # Title uses escape which keeps $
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
    # Mirror chart to repo root assets for Pages / Medium download convenience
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
