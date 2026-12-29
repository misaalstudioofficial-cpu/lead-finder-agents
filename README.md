# Lead Finder Agents (generic v1, $0)

**What it does:** whoever runs it answers a few intake questions first —
then specialist agents find businesses that need the service, check them,
score them, and produce one ranked lead list with evidence and outreach
drafts.

```
Intake -> Maps/directory agent -> Website agent -> Social agent
       -> Analyst (scoring) -> Reporter (ranked list + drafts)
```

## Test run included in this repo (2026-12-30)

- **Selling:** websites
- **Target:** dental clinics in Dammam, Al Khobar, Dhahran, Saihat (Saudi Arabia)
- **Good lead (Tier 1):** no website found + rating >= 4.3 + at least 30 reviews
- **Result:** 96 clinics ranked, **14 Tier 1** (12 clean after cautions),
  82 Tier 2 clearly labelled. Every row has a source link.

👉 **Start here:** [`output/lead-finder-testing.xlsx`](output/lead-finder-testing.xlsx)
— Excel workbook with "How to use", "Tier 1 only", "All leads merged",
"Dammam" and "Khobar-Dhahran-Saihat" sheets.
Full evidence + Arabic/English outreach drafts:
[`output/report.md`](output/report.md) and
[`output/report-expansion.md`](output/report-expansion.md).

## How to use it for your own leads

### Step 1 — Answer the intake questions
Edit `intake.json` (copy it for a new run):
1. What service are we selling? (websites? YouTube growth? marketing?)
2. Which business type + city/country first?
3. How many leads?
4. What counts as a good lead?

### Step 2 — Agents collect candidates
Specialist agents search public sources (Google Maps listings, public
directories, business websites, public social pages) and save one row per
business branch into a candidates file (`data/candidates.json` format):
name, city, area, rating, reviews, phone, email, website, website_status
(`found` / `social_or_form_only` / `none_found` / `unknown`), socials,
**source_url (required — no source, no row)**, notes.
This repo's `data/` files are the real collected candidates from the test
run. The scoring tool itself does not scrape anything.

### Step 3 — Score and report (plain steps, old Mac OK)
Python 3 standard library only, no installs, $0:
```sh
git clone https://github.com/misaalstudioofficial-cpu/lead-finder-agents.git
cd lead-finder-agents
python3 -m unittest discover -s tests -v
python3 lead_finder.py --intake intake.json --candidates data/candidates.json \
  --csv output/leads-dammam-dental-websites.csv --report output/report.md
```
Optional — rebuild the Excel workbook (needs `pip3 install openpyxl`):
```sh
python3 make_excel.py
```

## Scoring (transparent)
No website found +40 · social/form-only +32 · rating up to +25 ·
review count up to +20 · public phone +10 · verified social +5.
Tier 1 = no website (or social-only) + good rating. Tier 2 = clearly
labelled fill (has website / weaker rating / unverified). Tiers are
never mixed silently, and counts are never inflated to hit a target.

## Boundaries (please keep these)
Public business information only — what businesses publish for customers
to contact them. No private personal data, no scraping behind logins or
against site terms (LinkedIn: public pages only, carefully), no spam.
Outreach drafts only — a human approves and sends every message.
Never fabricate a lead or contact detail; missing = blank / "not found".
"No website" means *no website found in listing + web check* on the check
date, not proof none exists — re-check before outreach.

## Files
- `lead_finder.py` — intake/scoring/reporter engine (stdlib only)
- `intake.json`, `intake-expansion.json` — intake answers per run
- `data/` — collected candidates with sources
- `output/` — ranked CSVs, reports with drafts, testing Excel workbook
- `tests/` — unit tests (10 passing)
- `make_excel.py` — optional Excel builder
- `SHARE_WITH_FRIEND.md` — ready message to send a friend
