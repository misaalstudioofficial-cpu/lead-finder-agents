#!/usr/bin/env python3
"""Lead Finder Agents v1 (generic, stdlib only, $0).

Intake config -> candidate import (JSON/CSV) -> transparent scoring ->
ranked CSV + Markdown report with evidence and outreach drafts.

Rules: public business info only; never fabricate; every row needs a
source URL; missing fields stay blank / "not found". Drafts only --
a human approves and sends outreach. No scraping is done by this tool;
candidates are collected from public listings/search and imported.
"""
import argparse, csv, json, math, os, sys

SOCIAL_OR_FORM = ("forms.gle", "linktr.ee", "instagram.com", "facebook.com",
                  "wa.me", "whatsapp.com", "tiktok.com", "snapchat.com")

def website_status(c):
    """found | social_or_form_only | none_found | unknown"""
    st = (c.get("website_status") or "").strip()
    if st in ("found", "social_or_form_only", "none_found", "unknown"):
        return st
    if st == "none_in_listing":
        return "none_found"
    site = (c.get("website") or "").strip().lower()
    if not site:
        return "unknown"
    if any(d in site for d in SOCIAL_OR_FORM):
        return "social_or_form_only"
    return "found"

def tier(c, cfg):
    g = cfg["good_lead"]
    rating, reviews = c.get("rating"), c.get("reviews")
    good = (rating is not None and reviews is not None
            and rating >= g["min_rating"] and reviews >= g["min_reviews"])
    if website_status(c) in ("none_found", "social_or_form_only") and good:
        return 1
    return 2

def score(c, cfg):
    """Transparent points, max ~100. Returns (points, reasons)."""
    pts, why = 0, []
    st = website_status(c)
    if st == "none_found":
        pts += 40; why.append("+40 no website found in listing + web check")
    elif st == "social_or_form_only":
        pts += 32; why.append("+32 only social/form link, no real website")
    elif st == "unknown":
        pts += 5; why.append("+5 website status unknown (verify first)")
    else:
        why.append("+0 already has a website")
    r = c.get("rating")
    if r is not None:
        p = round(max(0, (r - 3.5)) / 1.5 * 25)
        pts += p; why.append("+%d rating %.1f" % (p, r))
    n = c.get("reviews")
    if n:
        p = round(min(20, math.log10(n + 1) / math.log10(2000) * 20))
        pts += p; why.append("+%d %d reviews" % (p, n))
    if (c.get("phone") or "").strip():
        pts += 10; why.append("+10 public phone present")
    socials = c.get("socials") or []
    if socials:
        pts += 5; why.append("+5 verified social presence")
    return pts, why

def outreach_draft(c, cfg):
    name, r, n = c["name"], c.get("rating"), c.get("reviews")
    city = c.get("city") or cfg["city"]
    proof_en = ("your %.1f-star rating from %d reviews" % (r, n)) if r and n else "your clinic's good reputation"
    proof_ar = ("تقييمكم %.1f من %d مراجعة" % (r, n)) if r and n else "سمعة عيادتكم الطيبة"
    en = ("Hello %s team, I noticed %s in %s, but I could not find an official "
          "website for the clinic. I build simple websites for dental clinics "
          "(services, doctors, location, WhatsApp booking). May I send you a "
          "short example made for your clinic? No obligation."
          % (name, proof_en, city))
    ar = ("السلام عليكم فريق %s، لاحظت %s في %s، لكن لم أجد موقعاً رسمياً "
          "للعيادة. أبني مواقع بسيطة لعيادات الأسنان (الخدمات، الأطباء، الموقع، "
          "حجز عبر واتساب). هل أرسل لكم مثالاً قصيراً مصمماً لعيادتكم؟ بدون أي التزام."
          % (name, proof_ar, city))
    return en, ar

def load_candidates(path):
    if path.endswith(".csv"):
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        for row in rows:
            for k in ("rating", "reviews"):
                try: row[k] = float(row[k]) if k == "rating" else int(float(row[k]))
                except (TypeError, ValueError): row[k] = None
            row["socials"] = [s for s in (row.get("socials") or "").split(";") if s]
        return rows
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data["candidates"] if isinstance(data, dict) else data

def rank(candidates, cfg):
    seen, out = set(), []
    for c in candidates:
        key = (c["name"].strip().lower(), (c.get("city") or "").strip().lower(),
               (c.get("area") or "").strip().lower())
        if key in seen:
            continue
        seen.add(key)
        if not (c.get("source_url") or "").strip():
            raise ValueError("Candidate without source_url: %s" % c["name"])
        c = dict(c)
        c["website_status"] = website_status(c)
        c["tier"] = tier(c, cfg)
        c["score"], c["score_reasons"] = score(c, cfg)
        out.append(c)
    out.sort(key=lambda c: (c["tier"], -c["score"],
                            -(c.get("reviews") or 0), c["name"]))
    return out[: cfg.get("quantity", 50)]

def write_csv(rows, path):
    fields = ["rank", "tier", "score", "name", "city", "area", "rating", "reviews",
              "phone", "email", "website", "website_status", "socials",
              "source_url", "notes"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for i, c in enumerate(rows, 1):
            w.writerow({"rank": i, "tier": c["tier"], "score": c["score"],
                        "name": c["name"], "city": c.get("city", ""), "area": c.get("area", ""),
                        "rating": c.get("rating") if c.get("rating") is not None else "",
                        "reviews": c.get("reviews") if c.get("reviews") is not None else "",
                        "phone": c.get("phone", ""), "email": c.get("email", ""),
                        "website": c.get("website", ""),
                        "website_status": c["website_status"],
                        "socials": "; ".join(c.get("socials") or []),
                        "source_url": c["source_url"],
                        "notes": c.get("notes", "")})

def write_report(rows, cfg, path, method_notes=""):
    t1 = [c for c in rows if c["tier"] == 1]
    t2 = [c for c in rows if c["tier"] == 2]
    L = []
    L.append("# Lead Finder report — %s for %s in %s, %s" % (
        cfg["service"], cfg["business_type"], cfg["city"], cfg["country"]))
    L.append("")
    L.append("Checked: %s. Intake: %d leads requested; good lead = %s, "
             "rating >= %.1f and >= %d reviews." % (
                 cfg.get("check_date", ""), cfg["quantity"],
                 cfg["good_lead"]["website"], cfg["good_lead"]["min_rating"],
                 cfg["good_lead"]["min_reviews"]))
    L.append("")
    L.append("**Tier 1 (no website found / social-only + good rating): %d**  " % len(t1))
    L.append("**Tier 2 (fill, clearly labelled — has website, weaker rating, "
             "or unverified): %d**  " % len(t2))
    L.append("**Total ranked rows: %d**" % len(rows))
    L.append("")
    L.append("## Ranked list")
    L.append("")
    L.append("| # | Tier | Score | Clinic | City | Area | Rating | Reviews | Phone | Website status | Source |")
    L.append("|---|------|-------|--------|------|------|--------|---------|-------|----------------|--------|")
    for i, c in enumerate(rows, 1):
        L.append("| %d | %d | %d | %s | %s | %s | %s | %s | %s | %s | [source](%s) |" % (
            i, c["tier"], c["score"], c["name"], c.get("city", ""), c.get("area", ""),
            c.get("rating") if c.get("rating") is not None else "not found",
            c.get("reviews") if c.get("reviews") is not None else "not found",
            c.get("phone") or "not found", c["website_status"], c["source_url"]))
    L.append("")
    L.append("## Top Tier 1 leads with outreach drafts (human approves/sends)")
    L.append("")
    for i, c in enumerate(t1[:10], 1):
        en, ar = outreach_draft(c, cfg)
        L.append("### %d. %s (%s) — score %d" % (i, c["name"], c.get("area", ""), c["score"]))
        L.append("- Rating/reviews: %s / %s; phone: %s; website: %s; socials: %s" % (
            c.get("rating"), c.get("reviews"), c.get("phone") or "not found",
            c["website_status"], "; ".join(c.get("socials") or []) or "not found"))
        L.append("- Why this score: %s" % "; ".join(c["score_reasons"]))
        L.append("- Source: %s" % c["source_url"])
        if c.get("notes"): L.append("- Notes: %s" % c["notes"])
        L.append("- Draft (EN): %s" % en)
        L.append("- Draft (AR): %s" % ar)
        L.append("")
    L.append("## Method and limits")
    L.append("")
    L.append(method_notes or "Public listings and web search only. "
             "'No website' means no website found in the listing + a targeted "
             "web check on the check date — absence in one listing is not proof. "
             "Ratings/phones come from the cited source and can change; "
             "conflicts are noted, not averaged. Social links are recorded only "
             "where verified in a public source. No outreach was sent.")
    L.append("")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--intake", default="intake.json")
    ap.add_argument("--candidates", default="data/candidates.json")
    ap.add_argument("--csv", default="output/leads.csv")
    ap.add_argument("--report", default="output/report.md")
    ap.add_argument("--method-notes", default="")
    a = ap.parse_args(argv)
    with open(a.intake, encoding="utf-8") as f:
        cfg = json.load(f)
    rows = rank(load_candidates(a.candidates), cfg)
    for p in (a.csv, a.report):
        os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    write_csv(rows, a.csv)
    write_report(rows, cfg, a.report, a.method_notes)
    t1 = sum(1 for c in rows if c["tier"] == 1)
    print("Rows: %d (Tier 1: %d, Tier 2: %d)" % (len(rows), t1, len(rows) - t1))
    print("CSV: %s\nReport: %s" % (a.csv, a.report))
    return 0

if __name__ == "__main__":
    sys.exit(main())
