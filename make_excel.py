#!/usr/bin/env python3
"""Build the testing Excel workbook from the ranked CSV outputs.

Optional helper (needs openpyxl: pip3 install openpyxl). The core
lead_finder.py itself is standard-library only.
"""
import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).parent
OUT = ROOT / "output" / "lead-finder-testing.xlsx"

HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
TIER1_FILL = PatternFill("solid", fgColor="E2EFDA")
WIDTHS = {"rank": 7, "tier": 7, "score": 8, "name": 42, "city": 14,
          "area": 20, "rating": 9, "reviews": 10, "phone": 17,
          "email": 22, "website": 34, "website_status": 18,
          "socials": 34, "source_url": 40, "notes": 55}


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def add_sheet(wb, title, rows):
    ws = wb.create_sheet(title)
    if not rows:
        ws["A1"] = "No rows"
        return ws
    headers = list(rows[0].keys())
    for col, h in enumerate(headers, 1):
        c = ws.cell(row=1, column=col, value=h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = HEADER_FILL
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(col)].width = WIDTHS.get(h, 18)
    for r, row in enumerate(rows, 2):
        for col, h in enumerate(headers, 1):
            v = row.get(h, "")
            if h in ("rank", "tier", "score", "reviews"):
                try:
                    v = int(v)
                except (TypeError, ValueError):
                    pass
            elif h == "rating":
                try:
                    v = float(v)
                except (TypeError, ValueError):
                    pass
            c = ws.cell(row=r, column=col, value=v)
            c.alignment = Alignment(vertical="top", wrap_text=(h in ("name", "notes", "website", "socials", "source_url")))
            if str(row.get("tier")) == "1":
                c.fill = TIER1_FILL
            if h in ("website", "socials", "source_url") and isinstance(v, str) and v.startswith("http"):
                c.hyperlink = v
                c.font = Font(color="0563C1", underline="single")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    return ws


def main():
    merged = read_csv(ROOT / "output/leads-merged-eastern-province.csv")
    dammam = read_csv(ROOT / "output/leads-dammam-dental-websites.csv")
    expansion = read_csv(ROOT / "output/leads-khobar-dhahran-saihat.csv")
    tier1 = [r for r in merged if str(r.get("tier")) == "1"]

    wb = Workbook()
    ws = wb.active
    ws.title = "How to use"
    ws.column_dimensions["A"].width = 110
    lines = [
        ("Lead Finder Agents — testing workbook", True),
        ("", False),
        ("Test run (2026-12-30): selling WEBSITES to DENTAL CLINICS in Dammam, Al Khobar, Dhahran and Saihat, Saudi Arabia.", False),
        ("Good lead (Tier 1) = no website found + rating >= 4.3 + at least 30 reviews.", False),
        (f"Result: {len(merged)} clinics ranked, {len(tier1)} Tier 1 (green rows), rest Tier 2 clearly labelled. Every row has a source_url.", False),
        ("", False),
        ("Sheets: 'Tier 1 only' = start here. 'All leads merged' = full ranked list. 'Dammam' and 'Khobar-Dhahran-Saihat' = the two runs.", False),
        ("Full evidence + Arabic/English outreach drafts: output/report.md and output/report-expansion.md in the repo.", False),
        ("", False),
        ("Rules: public business info only. No spam — a human approves and sends every message. 'No website' means none found in the listing + web check on 2026-12-30, re-check before outreach.", False),
        ("How to run your own search: see README.md in the repo (intake questions first, then agents collect candidates, then scoring + report).", False),
    ]
    for i, (text, bold) in enumerate(lines, 1):
        c = ws.cell(row=i, column=1, value=text)
        c.font = Font(bold=bold, size=14 if bold else 11)
        c.alignment = Alignment(wrap_text=True, vertical="top")

    add_sheet(wb, "Tier 1 only", tier1)
    add_sheet(wb, "All leads merged", merged)
    add_sheet(wb, "Dammam", dammam)
    add_sheet(wb, "Khobar-Dhahran-Saihat", expansion)
    OUT.parent.mkdir(exist_ok=True)
    wb.save(OUT)
    print(f"Wrote {OUT}  merged={len(merged)} tier1={len(tier1)} dammam={len(dammam)} expansion={len(expansion)}")


if __name__ == "__main__":
    main()
