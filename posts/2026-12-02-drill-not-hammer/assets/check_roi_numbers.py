"""Fail if ledger formulas, chart inputs, or prose figures disagree."""
from __future__ import annotations

import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
POST = HERE.parent
REPO = POST.parent.parent
ASSUMPTIONS = POST / "roi_assumptions.yaml"
PROSE_CANDIDATES = [
    POST / "article.md",
    REPO / "index.html",
    REPO / "site" / "index.html",
]


def money2(x: float | str | Decimal) -> float:
    """Commercial half-up to 2 decimals (not banker's round)."""
    return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def fail(msg: str) -> None:
    print(f"FAIL: {msg}", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    data = yaml.safe_load(ASSUMPTIONS.read_text(encoding="utf-8"))
    cursor = data["cursor"]
    headset = data["headset"]
    chart = data["chart"]

    monthly = float(cursor["monthly_usd"])
    rates = [float(r) for r in cursor["break_even_rates_usd_per_hour"]]
    hours = [float(h) for h in cursor["break_even_hours"]]
    for rate, hour in zip(rates, hours):
        expected = monthly / rate
        if abs(expected - hour) > 1e-9:
            fail(f"cursor break-even {monthly}/{rate} = {expected}, ledger has {hour}")
        if abs(hour - int(hour)) > 1e-9:
            fail(f"cursor hours should be integer for these rates; got {hour}")

    purchase = float(headset["purchase_usd"])
    months = int(headset["warranty_months"])
    spw = int(headset["shifts_per_week"])
    wpm = int(headset["weeks_per_month_model"])
    spm = int(headset["shifts_per_month"])
    if spw * wpm != spm:
        fail(f"shifts_per_month {spm} != {spw}*{wpm}")

    amort_exact = purchase / months
    m1_exact = purchase / spm
    m6_exact = purchase / (spm * 6)
    end_exact = purchase / (spm * months)

    checks = [
        ("monthly_amort", amort_exact, headset["monthly_amort_exact"], headset["monthly_amort_display"]),
        ("month1", m1_exact, headset["cost_per_shift_month1_exact"], headset["cost_per_shift_month1_display"]),
        ("6mo", m6_exact, headset["cost_per_shift_6mo_exact"], headset["cost_per_shift_6mo_display"]),
        ("end", end_exact, headset["cost_per_shift_end_exact"], headset["cost_per_shift_end_display"]),
    ]
    for name, exact, ledger_exact, display in checks:
        if abs(exact - float(ledger_exact)) > 1e-9:
            fail(f"{name} exact {exact} != ledger {ledger_exact}")
        if money2(exact) != money2(display):
            fail(f"{name} display {display} != half-up(exact)={money2(exact)}")

    left_vals = [float(v) for v in chart["left_values"]]
    right_vals = [float(v) for v in chart["right_values"]]
    if left_vals != hours:
        fail(f"chart left_values {left_vals} != break_even_hours {hours}")
    expected_right = [
        money2(headset["cost_per_shift_month1_display"]),
        money2(headset["cost_per_shift_6mo_display"]),
        money2(headset["cost_per_shift_end_display"]),
    ]
    if [money2(v) for v in right_vals] != expected_right:
        fail(f"chart right_values {right_vals} != display {expected_right}")

    if 1.0 in right_vals and money2(m6_exact) != 1.0:
        fail("chart still uses 1.00 for 6-month cost; expected 1.08")
    if 0.25 in right_vals and money2(end_exact) != 0.25:
        fail("chart still uses 0.25 for end cost; expected 0.27")

    prose_paths = [p for p in PROSE_CANDIDATES if p.is_file()]
    if not prose_paths:
        fail("no prose files found to check")

    required = list(data.get("prose_must_contain") or [])
    banned = [
        (r"\$5\.40", "$5.40 (use $5.38)"),
        (r"about \$1 a shift", "about $1 (use $1.08)"),
        (r"about 25 cents", "about 25 cents (use $0.27)"),
        (r"about \$1\.00", "about $1.00"),
    ]

    for path in prose_paths:
        raw = path.read_text(encoding="utf-8")
        # Import HTML uses &#36; so Medium keeps digits; normalize for checks.
        text = raw.replace("&#36;", "$").replace("&#x24;", "$")
        for needle in required:
            if needle not in text:
                fail(f"{path.name} missing required figure/phrase: {needle!r}")
        for pattern, label in banned:
            if re.search(pattern, text):
                fail(f"{path.name} still contains banned inconsistent figure: {label}")
        if path.suffix == ".html":
            if re.search(r"Why I Pay\s+a Month", text):
                fail(f"{path.name} title/meta still drops $60")
            title = text.split("<title>", 1)[-1].split("</title>", 1)[0]
            if "$60" not in title:
                fail(f"{path.name} <title> missing $60")
            # Bare $ before a digit is unsafe for Medium Import.
            if re.search(r"\$\d", raw):
                fail(
                    f"{path.name} still has bare $digits; use &#36; for Medium Import safety"
                )
            if "cursor-roi-both-tools.png" not in raw or "<img" not in raw.lower():
                fail(f"{path.name} missing embedded chart <img> for Medium Import")

    print("OK: ledger formulas, chart inputs, and prose figures agree")
    for p in prose_paths:
        try:
            rel = p.relative_to(REPO)
        except ValueError:
            rel = p
        print(f"  checked {rel}")
    raise SystemExit(0)


if __name__ == "__main__":
    main()
