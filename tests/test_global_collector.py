import unittest
from unittest.mock import patch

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

    def test_collect_url_quarantines_binary_content(self):
        collector = GlobalCollector()

        class FakeHeaders:
            def get(self, name, default=""):
                if name == "Content-Type":
                    return "application/octet-stream"
                return default

        class FakeResponse:
            status = 200
            headers = FakeHeaders()

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_value, traceback):
                return False

            def read(self, size=-1):
                return b"\\x00\\x01\\x02\\xff"

        with patch("core.global_collector.urlopen", return_value=FakeResponse()):
            observation = collector.collect_url(
                url="https://example.test/binary",
                source_name="test_binary",
                source_type="test_web",
            )

        self.assertFalse(observation["content_available"])
        self.assertFalse(observation["content_validation"]["accepted"])
        self.assertEqual(
            observation["content_validation"]["status"],
            "quarantined",
        )

    def test_collect_url_preserves_freshness_headers(self):
        collector = GlobalCollector()

        class FakeHeaders:
            def items(self):
                return [
                    ("Content-Type", "text/html; charset=utf-8"),
                    ("Date", "Tue, 07 Oct 2026 06:00:00 GMT"),
                    ("Last-Modified", "Mon, 06 Oct 2026 12:00:00 GMT"),
                    ("ETag", '"fresh-123"'),
                    ("Expires", "Wed, 08 Oct 2026 06:00:00 GMT"),
                    ("Cache-Control", "max-age=3600"),
                ]

            def get(self, name, default=""):
                values = dict(self.items())
                return values.get(name, default)

        class FakeResponse:
            status = 200
            headers = FakeHeaders()

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_value, traceback):
                return False

            def read(self, size=-1):
                return b"<html><body>Open opportunity</body></html>"

        with patch(
            "core.global_collector.urlopen",
            return_value=FakeResponse(),
        ):
            observation = collector.collect_url(
                url="https://example.test/fresh",
                source_name="test_freshness",
                source_type="test_web",
            )

        self.assertEqual(observation["retrieval"]["status"], "SUCCESS")
        self.assertEqual(
            observation["retrieval"]["headers"],
            {
                "date": "Tue, 07 Oct 2026 06:00:00 GMT",
                "last-modified": "Mon, 06 Oct 2026 12:00:00 GMT",
                "etag": '"fresh-123"',
                "expires": "Wed, 08 Oct 2026 06:00:00 GMT",
                "cache-control": "max-age=3600",
            },
        )

    def test_binary_content_is_rejected_or_quarantined(self):
        collector = GlobalCollector()

        binary_content = (
            b"\x00\x01\x02\x03\xff\xfe\x00"
            b"\x89PNG\r\n\x1a\n"
            b"\x00\x00\x00\x00"
        )

        observation = {
            "source": {
                "name": "test_binary",
                "source_type": "test_web",
                "url": "https://example.test/binary",
            },
            "retrieval": {
                "status": "SUCCESS",
                "content_type": "application/octet-stream",
            },
        }

        result = collector.validate_content(
            observation=observation,
            content=binary_content,
        )

        self.assertFalse(result["accepted"])
        self.assertIn(
            result["status"],
            {"rejected", "quarantined"},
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



    def test_html_boilerplate_regions_are_excluded(self):
        collector = GlobalCollector()

        html = """
        <html>
        <body>
            <header>
                <nav>Home Jobs Contact Login</nav>
            </header>

            <main>
                <h1>Python Data Quality Contract</h1>
                <p>A client needs data cleaning and validation services.</p>
                <h2>Deliverables</h2>
                <ul>
                    <li>Clean the supplied dataset.</li>
                    <li>Validate the cleaned data.</li>
                </ul>
            </main>

            <aside>
                Related jobs and advertisements
            </aside>

            <footer>
                Privacy Terms Cookie Settings
            </footer>

            <script>
                JavaScript boilerplate must not become a requirement.
            </script>

            <style>
                .site-noise { display: none; }
            </style>
        </body>
        </html>
        """

        observation = {
            "source": {
                "name": "test_source",
                "source_type": "test_web",
                "url": "https://example.test/boilerplate",
            }
        }

        extracted = collector.extract_text(
            observation=observation,
            content=html,
        )
        cleaned = collector.clean_extracted_text(extracted)
        cleaned_text = cleaned["text"]

        self.assertIn("Python Data Quality Contract", cleaned_text)
        self.assertIn(
            "A client needs data cleaning and validation services.",
            cleaned_text,
        )
        self.assertIn("Clean the supplied dataset.", cleaned_text)
        self.assertIn("Validate the cleaned data.", cleaned_text)

        self.assertNotIn("Home Jobs Contact Login", cleaned_text)
        self.assertNotIn(
            "Related jobs and advertisements",
            cleaned_text,
        )
        self.assertNotIn(
            "Privacy Terms Cookie Settings",
            cleaned_text,
        )
        self.assertNotIn(
            "JavaScript boilerplate must not become a requirement.",
            cleaned_text,
        )
        self.assertNotIn(
            ".site-noise { display: none; }",
            cleaned_text,
        )

if __name__ == "__main__":
    unittest.main()
