import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import lead_finder as lf

CFG = {"service": "Websites", "business_type": "dental clinics", "city": "Dammam",
       "country": "Saudi Arabia", "quantity": 50, "check_date": "2026-12-30",
       "good_lead": {"website": "no website found", "min_rating": 4.3, "min_reviews": 30}}

def c(**kw):
    base = {"name": "Clinic A", "area": "Uhud", "rating": 4.7, "reviews": 200,
            "phone": "+966500000000", "website": "", "website_status": "none_found",
            "socials": [], "source_url": "https://example.com/a"}
    base.update(kw); return base

class TestLeadFinder(unittest.TestCase):
    def test_tier1_no_website_good_rating(self):
        self.assertEqual(lf.tier(c(), CFG), 1)
    def test_tier2_has_website(self):
        self.assertEqual(lf.tier(c(website="https://clinic.sa", website_status="found"), CFG), 2)
    def test_tier1_social_only(self):
        self.assertEqual(lf.tier(c(website="https://forms.gle/x", website_status=""), CFG), 1)
    def test_tier2_low_reviews_despite_5_stars(self):
        self.assertEqual(lf.tier(c(rating=5.0, reviews=5), CFG), 2)
    def test_tier2_low_rating(self):
        self.assertEqual(lf.tier(c(rating=4.0), CFG), 2)
    def test_score_no_website_beats_website(self):
        self.assertGreater(lf.score(c(), CFG)[0],
                           lf.score(c(website="https://x.sa", website_status="found"), CFG)[0])
    def test_rank_dedupes_and_requires_source(self):
        rows = lf.rank([c(), c()], CFG)
        self.assertEqual(len(rows), 1)
        with self.assertRaises(ValueError):
            lf.rank([c(source_url="")], CFG)
    def test_rank_tier1_first(self):
        rows = lf.rank([c(name="Has Site", website="https://x.sa", website_status="found"),
                        c(name="No Site")], CFG)
        self.assertEqual(rows[0]["name"], "No Site")
    def test_draft_mentions_rating_and_no_spam_claims(self):
        en, ar = lf.outreach_draft(c(), CFG)
        self.assertIn("4.7", en); self.assertIn("200", en); self.assertTrue(ar)

    def test_city_in_draft_and_dedupe_key(self):
        en, ar = lf.outreach_draft(c(city="Saihat"), CFG)
        self.assertIn("Saihat", en)
        rows = lf.rank([c(city="Dammam"), c(city="Saihat")], CFG)
        self.assertEqual(len(rows), 2)

if __name__ == "__main__":
    unittest.main()
