import unittest

from core.project_promotion_intelligence import ProjectPromotionIntelligence


class TestProjectPromotionIntelligence(unittest.TestCase):
    def setUp(self):
        self.engine = ProjectPromotionIntelligence({
            "name": "Xyfuss God Mode",
            "description": "Python software engineering automation and data quality intelligence",
            "keywords": ["Python", "automation", "data quality"],
            "capabilities": ["workflow automation", "software development"],
            "target_audience": ["developers", "engineering teams"],
        })

    def test_strong_match_is_scored_without_external_side_effects(self):
        result = self.engine.evaluate_candidate({
            "title": "Python workflow automation for developers",
            "description": "Engineering teams need data quality tools.",
            "source": "test-source",
            "url": "https://example.org/opportunity",
        })

        self.assertEqual(result["status"], "strong_match")
        self.assertGreaterEqual(result["score"], 50)
        self.assertIn("python", result["matched_terms"])
        self.assertFalse(result["external_contact_performed"])

    def test_invalid_url_is_held(self):
        result = self.engine.evaluate_candidate({
            "title": "Python automation",
            "description": "For developers",
            "source": "test-source",
            "url": "file:///etc/passwd",
        })

        self.assertEqual(result["status"], "hold")
        self.assertIn("invalid_public_http_url", result["reasons"])

    def test_missing_source_is_held(self):
        result = self.engine.evaluate_candidate({
            "title": "Python automation",
            "description": "For developers",
            "url": "https://example.org",
        })

        self.assertEqual(result["status"], "hold")
        self.assertIn("missing_source", result["reasons"])

    def test_draft_requires_review_and_is_never_sent(self):
        candidate = {
            "title": "Python automation for developers",
            "description": "Engineering teams",
            "source": "test-source",
            "url": "https://example.org",
        }
        assessment = self.engine.evaluate_candidate(candidate)
        draft = self.engine.prepare_outreach_draft(candidate, assessment)

        self.assertEqual(draft["status"], "draft")
        self.assertTrue(draft["requires_human_approval"])
        self.assertFalse(draft["sent"])
        self.assertFalse(draft["scheduled"])


    def test_discovery_scores_public_candidates_without_work_or_lead_mutation(self):
        class FakeProvider:
            def search(self, query):
                return [{
                    "title": "Python automation for engineering teams",
                    "description": "Developer tools and data quality workflows",
                    "source": "public-search",
                    "source_type": "search_engine",
                    "url": "https://example.org/team",
                }]

        class FakeURLDiscovery:
            def search(self, provider, query):
                return {"accepted": provider.search(query), "rejected": []}

        result = self.engine.discover_candidates(
            FakeProvider(), FakeURLDiscovery(),
            ["open source Python engineering teams"],
        )
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["candidate_count"], 1)
        self.assertFalse(result["external_contact_performed"])
        self.assertFalse(result["records_mutated"])
        self.assertFalse(result["publishing_performed"])
        self.assertFalse(result["assessments"][0]["outreach"]["sent"])

    def test_discovery_requires_queries(self):
        with self.assertRaises(ValueError):
            self.engine.discover_candidates(object(), object(), [])

    def test_low_match_does_not_generate_draft(self):
        candidate = {
            "title": "Gardening tips",
            "description": "Growing flowers",
            "source": "test-source",
            "url": "https://example.org",
        }
        assessment = self.engine.evaluate_candidate(candidate)
        draft = self.engine.prepare_outreach_draft(candidate, assessment)

        self.assertEqual(assessment["status"], "low_match")
        self.assertEqual(draft["status"], "not_prepared")
        self.assertEqual(draft["draft"], "")


if __name__ == "__main__":
    unittest.main()
