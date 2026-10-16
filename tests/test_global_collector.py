import shutil
from pathlib import Path
import socket
import ssl
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.request import Request

import core.global_collector as global_collector_module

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

    def test_extract_json_ld_unwraps_nested_graph(self):
        collector = GlobalCollector()

        html = """
        <html>
        <head>
            <script type="application/ld+json">
            {
                "@context": "https://schema.org/",
                "@graph": [
                    {
                        "@type": "Organization",
                        "name": "Example Company"
                    },
                    {
                        "@type": "JobPosting",
                        "title": "Senior Engagement Manager",
                        "description": "Manage customer engagement."
                    }
                ]
            }
            </script>
        </head>
        </html>
        """

        observation = {
            "source": {
                "name": "test_source",
                "source_type": "test_web",
                "url": "https://example.test/nested-job",
            }
        }

        result = collector.extract_json_ld(
            observation=observation,
            content=html,
        )

        job_postings = [
            record
            for record in result["records"]
            if record.get("@type") == "JobPosting"
        ]

        self.assertTrue(result["available"])
        self.assertEqual(len(job_postings), 1)
        self.assertEqual(
            job_postings[0]["title"],
            "Senior Engagement Manager",
        )
        self.assertEqual(
            job_postings[0]["description"],
            "Manage customer engagement.",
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

        with patch("core.global_collector._validate_public_url"), \
             patch("core.global_collector.build_opener") as mock_build_opener:
            mock_build_opener.return_value.open.return_value = FakeResponse()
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

        with patch("core.global_collector._validate_public_url"), \
             patch("core.global_collector.build_opener") as mock_build_opener:
            mock_build_opener.return_value.open.return_value = FakeResponse()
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

    def test_collect_url_truncates_oversized_response(self):
        collector = GlobalCollector(max_content_bytes=12)

        class FakeHeaders:
            def get(self, name, default=""):
                if name == "Content-Type":
                    return "text/html"
                return default

            def items(self):
                return [("Content-Type", "text/html")]

        class FakeResponse:
            status = 200
            headers = FakeHeaders()

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_value, traceback):
                return False

            def read(self, size=-1):
                self.requested_read_size = size
                return b"<html>12345678901234567890</html>"

        response = FakeResponse()

        with patch("core.global_collector._validate_public_url"), patch("core.global_collector.build_opener") as mock_build_opener:
            mock_build_opener.return_value.open.return_value = response
            observation = collector.collect_url(
                url="https://example.test/oversized",
                source_name="test_size_limit",
                source_type="test_web",
            )

        self.assertEqual(response.requested_read_size, 13)
        self.assertEqual(observation["retrieval"]["bytes_received"], 12)
        self.assertTrue(observation["retrieval"]["content_truncated"])
        self.assertEqual(len(observation["content"]), 12)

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

    def test_validate_public_url_rejects_embedded_credentials(self):
        with self.assertRaisesRegex(ValueError, "embedded credentials"):
            global_collector_module._validate_public_url(
                "https://user:secret@example.com/"
            )

    def test_validate_public_url_rejects_nonstandard_ports(self):
        urls = (
            "http://example.com:8080/",
            "https://example.com:8443/",
        )

        for url in urls:
            with self.subTest(url=url):
                with self.assertRaisesRegex(ValueError, "standard HTTP and HTTPS ports"):
                    global_collector_module._validate_public_url(url)

    def test_validate_public_url_rejects_private_ip_resolution(self):
        private_result = [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                socket.IPPROTO_TCP,
                "",
                ("192.168.1.10", 80),
            )
        ]

        with patch(
            "core.global_collector.socket.getaddrinfo",
            return_value=private_result,
        ):
            with self.assertRaisesRegex(ValueError, "non-public IP address"):
                global_collector_module._validate_public_url(
                    "http://private.example/"
                )

    def test_validate_public_url_rejects_mixed_public_and_private_dns(self):
        mixed_results = [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                socket.IPPROTO_TCP,
                "",
                ("93.184.216.34", 80),
            ),
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                socket.IPPROTO_TCP,
                "",
                ("192.168.1.10", 80),
            ),
        ]

        with patch(
            "core.global_collector.socket.getaddrinfo",
            return_value=mixed_results,
        ):
            with self.assertRaisesRegex(ValueError, "non-public IP address"):
                global_collector_module._validate_public_url(
                    "http://mixed-dns.example/"
                )

    def test_pinned_connection_uses_validated_numeric_ip(self):
        connection = global_collector_module._PinnedHTTPConnection(
            "example.com",
            pinned_addresses=("93.184.216.34",),
        )
        expected_socket = object()

        with patch(
            "core.global_collector.socket.create_connection",
            return_value=expected_socket,
        ) as create_connection:
            result = connection._create_pinned_connection(
                ("example.com", 80),
                5,
                None,
            )

        self.assertIs(result, expected_socket)
        create_connection.assert_called_once_with(
            ("93.184.216.34", 80),
            5,
            None,
        )
        connection.close()

    def test_pinned_https_connection_preserves_original_hostname(self):
        connection = global_collector_module._PinnedHTTPSConnection(
            "example.com",
            pinned_addresses=("93.184.216.34",),
        )

        try:
            self.assertEqual(connection.host, "example.com")
            self.assertEqual(
                connection._pinned_addresses,
                ("93.184.216.34",),
            )
        finally:
            connection.close()

    def test_pinned_https_handler_passes_tls_context_and_addresses(self):
        handler = global_collector_module._PinnedHTTPSHandler()
        addresses = ("93.184.216.34",)

        with patch(
            "core.global_collector._resolve_and_validate_public_url",
            return_value=(None, addresses),
        ):
            with patch.object(
                handler,
                "do_open",
                return_value=object(),
            ) as do_open:
                result = handler.https_open(
                    Request("https://example.com/")
                )

        self.assertIsNotNone(result)

        args, kwargs = do_open.call_args
        self.assertIs(
            args[0],
            global_collector_module._PinnedHTTPSConnection,
        )
        self.assertIs(kwargs["context"], handler._context)
        self.assertEqual(kwargs["pinned_addresses"], addresses)

    def test_pinned_https_rejects_untrusted_certificate(self):
        openssl = shutil.which("openssl")
        if openssl is None:
            self.skipTest("OpenSSL is required to generate a temporary certificate.")

        with tempfile.TemporaryDirectory(prefix="xyfuss_tls_test_") as temp_dir:
            cert_path = str(Path(temp_dir) / "server.crt")
            key_path = str(Path(temp_dir) / "server.key")

            subprocess.run(
                [
                    openssl,
                    "req",
                    "-x509",
                    "-newkey",
                    "rsa:2048",
                    "-nodes",
                    "-keyout",
                    key_path,
                    "-out",
                    cert_path,
                    "-days",
                    "1",
                    "-subj",
                    "/CN=example.com",
                    "-addext",
                    "subjectAltName=DNS:example.com",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            server_context.load_cert_chain(cert_path, key_path)

            listener = socket.socket()
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            listener.settimeout(5)
            port = listener.getsockname()[1]

            def serve_once():
                try:
                    raw_socket, _address = listener.accept()
                    with raw_socket:
                        try:
                            with server_context.wrap_socket(
                                raw_socket,
                                server_side=True,
                            ):
                                pass
                        except (ssl.SSLError, OSError):
                            pass
                except (socket.timeout, OSError):
                    pass
                finally:
                    listener.close()

            server_thread = threading.Thread(
                target=serve_once,
                daemon=True,
            )
            server_thread.start()

            connection = global_collector_module._PinnedHTTPSConnection(
                "example.com",
                port=port,
                context=ssl.create_default_context(),
                timeout=3,
                pinned_addresses=("127.0.0.1",),
            )

            try:
                with self.assertRaises(ssl.SSLCertVerificationError):
                    connection.connect()
            finally:
                connection.close()
                listener.close()
                server_thread.join(timeout=6)

            self.assertFalse(
                server_thread.is_alive(),
                "Local TLS test server did not terminate.",
            )

    def test_redirect_handler_rejects_private_destination(self):
        private_result = [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                socket.IPPROTO_TCP,
                "",
                ("192.168.1.10", 80),
            )
        ]
        handler = global_collector_module._SafeRedirectHandler()
        request = Request("https://example.com/")

        with patch(
            "core.global_collector.socket.getaddrinfo",
            return_value=private_result,
        ):
            with self.assertRaisesRegex(ValueError, "non-public IP address"):
                handler.redirect_request(
                    request,
                    None,
                    302,
                    "Found",
                    {},
                    "http://private.example/",
                )


    def test_extract_links_preserves_application_link_evidence(self):
        collector = GlobalCollector()
        observation = {
            "source": {
                "name": "test_source",
                "source_type": "test_web",
                "url": "https://example.test/jobs/123",
            }
        }
        html = """
        <html><body>
            <main>
                <h1>Senior Engagement Manager</h1>
                <a href="/jobs/123/apply">Apply for this job</a>
                <a href="https://careers.example.org/role">Official careers page</a>
                <a href="javascript:void(0)">Unsafe scheme</a>
            </main>
        </body></html>
        """

        result = collector.extract_links(
            observation=observation,
            content=html,
        )

        links = result["links"]
        self.assertTrue(result["available"])
        self.assertEqual(result["link_count"], 2)
        self.assertIn(
            {
                "text": "Apply for this job",
                "url": "https://example.test/jobs/123/apply",
            },
            links,
        )
        self.assertIn(
            {
                "text": "Official careers page",
                "url": "https://careers.example.org/role",
            },
            links,
        )
        self.assertTrue(
            all(link["url"].startswith(("http://", "https://")) for link in links)
        )
        self.assertEqual(result["source"], observation["source"])

    def test_extract_links_excludes_navigation_and_forms(self):
        collector = GlobalCollector()
        observation = {
            "source": {
                "name": "test_source",
                "source_type": "test_web",
                "url": "https://example.test/jobs/123",
            }
        }
        html = """
        <html><body>
            <nav><a href="/navigation-apply">Apply</a></nav>
            <form action="/submit">
                <a href="/form-apply">Apply now</a>
            </form>
            <main>
                <a href="/jobs/123/apply">Apply for this job</a>
            </main>
        </body></html>
        """

        result = collector.extract_links(
            observation=observation,
            content=html,
        )

        self.assertEqual(
            result["links"],
            [{
                "text": "Apply for this job",
                "url": "https://example.test/jobs/123/apply",
            }],
        )


    def test_extract_links_prioritises_application_link_beyond_limit(self):
        collector = GlobalCollector()
        observation = {
            "source": {
                "name": "test_source",
                "source_type": "test_web",
                "url": "https://example.test/jobs/123",
            }
        }

        ordinary_links = "".join(
            f'<a href="/resource/{index}">Resource {index}</a>'
            for index in range(105)
        )
        html = (
            "<html><body><main>"
            + ordinary_links
            + '<a href="/jobs/123/apply">Apply Now</a>'
            + "</main></body></html>"
        )

        result = collector.extract_links(
            observation=observation,
            content=html,
        )

        self.assertEqual(result["link_count"], 100)
        self.assertTrue(result["truncated"])
        self.assertIn(
            {
                "text": "Apply Now",
                "url": "https://example.test/jobs/123/apply",
            },
            result["links"],
        )
        self.assertNotIn(
            {
                "text": "Resource 104",
                "url": "https://example.test/resource/104",
            },
            result["links"],
        )

if __name__ == "__main__":
    unittest.main()
