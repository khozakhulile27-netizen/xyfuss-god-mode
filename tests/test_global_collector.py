import unittest

from core.global_collector import GlobalCollector


class GlobalCollectorTests(unittest.TestCase):
    def test_extract_json_ld_job_posting(self):
        collector = GlobalCollector()

        html = """
        <html>
        <head>
            <title>Python Data Extraction Contract</title>
            <script type="application/ld+json">
            {
                "@context": "https://schema.org",
                "@type": "JobPosting",
                "title": "Python Data Extraction Contract",
                "description": "Extract and validate structured datasets.",
                "employmentType": "CONTRACTOR",
                "jobLocationType": "TELECOMMUTE"
            }
            </script>
        </head>
        <body>
            <h1>Python Data Extraction Contract</h1>
            <p>Remote data extraction work.</p>
        </body>
        </html>
        """

        observation = {
            "source": {
                "name": "test_source",
                "source_type": "test_web",
                "url": "https://example.test/job",
            }
        }

        result = collector.extract_json_ld(
            observation=observation,
            content=html,
        )

        self.assertTrue(result["available"])
        self.assertEqual(len(result["records"]), 1)

        record = result["records"][0]

        self.assertEqual(record["@type"], "JobPosting")
        self.assertEqual(
            record["title"],
            "Python Data Extraction Contract",
        )
        self.assertEqual(
            record["description"],
            "Extract and validate structured datasets.",
        )
        self.assertEqual(
            record["employmentType"],
            "CONTRACTOR",
        )
        self.assertEqual(
            record["jobLocationType"],
            "TELECOMMUTE",
        )
        self.assertEqual(
            result["source"]["url"],
            "https://example.test/job",
        )

    def test_extract_json_ld_supports_multiple_records(self):
        collector = GlobalCollector()

        html = """
        <html>
        <head>
            <script type="application/ld+json">
            [
                {
                    "@context": "https://schema.org",
                    "@type": "JobPosting",
                    "title": "Data Cleaning Contract"
                },
                {
                    "@context": "https://schema.org",
                    "@type": "Organization",
                    "name": "Example Company"
                }
            ]
            </script>
        </head>
        <body>
            <p>Visible page content.</p>
        </body>
        </html>
        """

        observation = {
            "source": {
                "name": "test_source",
                "source_type": "test_web",
                "url": "https://example.test/jobs",
            }
        }

        result = collector.extract_json_ld(
            observation=observation,
            content=html,
        )

        self.assertTrue(result["available"])
        self.assertEqual(len(result["records"]), 2)
        self.assertEqual(
            result["records"][0]["@type"],
            "JobPosting",
        )
        self.assertEqual(
            result["records"][1]["@type"],
            "Organization",
        )

    def test_extract_json_ld_ignores_malformed_blocks(self):
        collector = GlobalCollector()

        html = """
        <html>
        <head>
            <script type="application/ld+json">
            {"@context":"https://schema.org","@type":"JobPosting",}
            </script>

            <script type="application/ld+json">
            {
                "@context": "https://schema.org",
                "@type": "JobPosting",
                "title": "Valid Contract"
            }
            </script>
        </head>
        </html>
        """

        observation = {
            "source": {
                "name": "test_source",
                "source_type": "test_web",
                "url": "https://example.test/mixed",
            }
        }

        result = collector.extract_json_ld(
            observation=observation,
            content=html,
        )

        self.assertTrue(result["available"])
        self.assertEqual(len(result["records"]), 1)
        self.assertEqual(
            result["records"][0]["title"],
            "Valid Contract",
        )

    def test_existing_html_cleaning_remains_available(self):
        collector = GlobalCollector()

        html = """
        <html>
        <head>
            <script type="application/ld+json">
            {"@type":"JobPosting","title":"Hidden Structured Job"}
            </script>
            <style>.noise { display: none; }</style>
        </head>
        <body>
            <h1>Visible Job</h1>
            <p>Clean this visible text.</p>
        </body>
        </html>
        """

        observation = {
            "source": {
                "name": "test_source",
                "source_type": "test_web",
                "url": "https://example.test/cleaning",
            }
        }

        extracted = collector.extract_text(
            observation=observation,
            content=html,
        )
        cleaned = collector.clean_extracted_text(extracted)

        self.assertIn("Visible Job", cleaned["text"])
        self.assertIn("Clean this visible text.", cleaned["text"])
        self.assertNotIn("Hidden Structured Job", cleaned["text"])


if __name__ == "__main__":
    unittest.main()
