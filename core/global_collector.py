from datetime import datetime
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


class GlobalCollector:
    """
    Controlled public-information collector for Xyfuss.

    Responsibilities:
    - retrieve publicly accessible web resources
    - preserve source provenance
    - return structured observations
    - avoid automatic trust or memory writes

    This layer does not decide whether collected information is true.
    Evidence evaluation and synthesis happen downstream.
    """

    VERSION = 1

    def __init__(self, timeout=15, max_content_bytes=200000):
        self.timeout = int(timeout)
        self.max_content_bytes = int(max_content_bytes)
        if self.max_content_bytes <= 0:
            raise ValueError("max_content_bytes must be greater than zero.")
        self.observations = []
        self.last_observation = None

    def collect_url(
        self,
        url,
        source_name="public_web",
        source_type="web",
    ):
        """
        Retrieve a publicly accessible URL.

        Returns structured observation data rather than raw content
        being written into Xyfuss memory.
        """

        url = str(url).strip()

        if not url:
            raise ValueError("URL is required.")

        if not (
            url.startswith("http://")
            or url.startswith("https://")
        ):
            raise ValueError(
                "Only HTTP and HTTPS URLs are supported."
            )

        started = datetime.now()

        request = Request(
            url,
            headers={
                "User-Agent": (
                    "Xyfuss-God-Mode/1.0 "
                    "public-research-client"
                )
            },
        )

        try:
            with urlopen(
                request,
                timeout=self.timeout,
            ) as response:

                content_type = response.headers.get(
                    "Content-Type",
                    "",
                )

                response_headers = {}
                if hasattr(response.headers, "items"):
                    response_headers = {
                        str(key).lower(): str(value)
                        for key, value in response.headers.items()
                        if str(key).lower()
                        in {
                            "date",
                            "last-modified",
                            "etag",
                            "expires",
                            "cache-control",
                        }
                    }

                body = response.read(self.max_content_bytes + 1)
                content_truncated = len(body) > self.max_content_bytes
                if content_truncated:
                    body = body[:self.max_content_bytes]

                finished = datetime.now()

                validation_observation = {
                    "retrieval": {
                        "content_type": content_type,
                    },
                }
                validation = self.validate_content(
                    observation=validation_observation,
                    content=body,
                )

                observation = {
                    "type": "external_observation",
                    "source": {
                        "name": str(source_name),
                        "source_type": str(source_type),
                        "url": url,
                    },
                    "retrieval": {
                        "status": "SUCCESS",
                        "started_at": started.isoformat(),
                        "finished_at": finished.isoformat(),
                        "status_code": response.status,
                        "content_type": content_type,
                        "headers": response_headers,
                        "bytes_received": len(body),
                        "content_truncated": content_truncated,
                    },
                    "content_available": bool(body) and validation["accepted"],
                    "content": body,
            "content_validation": validation,
                    "summary": (
                        "Public resource retrieved successfully. "
                        "Content is available for downstream "
                        "processing and evidence evaluation."
                    ),
                    "processed": False,
                    "collected_at": finished.isoformat(),
                }

        except HTTPError as error:

            finished = datetime.now()

            observation = {
                "type": "external_observation",
                "source": {
                    "name": str(source_name),
                    "source_type": str(source_type),
                    "url": url,
                },
                "retrieval": {
                    "status": "HTTP_ERROR",
                    "started_at": started.isoformat(),
                    "finished_at": finished.isoformat(),
                    "status_code": error.code,
                },
                "content_available": False,
                "summary": (
                    "The public resource could not be retrieved "
                    "because the server returned an HTTP error."
                ),
                "processed": False,
                "collected_at": finished.isoformat(),
            }

        except (URLError, TimeoutError, OSError) as error:

            finished = datetime.now()

            observation = {
                "type": "external_observation",
                "source": {
                    "name": str(source_name),
                    "source_type": str(source_type),
                    "url": url,
                },
                "retrieval": {
                    "status": "COLLECTION_ERROR",
                    "started_at": started.isoformat(),
                    "finished_at": finished.isoformat(),
                    "error": str(error),
                },
                "content_available": False,
                "summary": (
                    "The public resource could not be collected."
                ),
                "processed": False,
                "collected_at": finished.isoformat(),
            }

        self.observations.append(observation)
        self.last_observation = observation

        return observation

    def validate_content(self, observation, content):
        content_type = (
            observation.get("retrieval", {}).get("content_type", "")
            or ""
        ).lower()

        if not content:
            return {
                "accepted": False,
                "status": "rejected",
                "reason": "empty_content",
            }

        binary_types = (
            "application/octet-stream",
            "application/pdf",
            "application/zip",
            "application/x-rar-compressed",
            "application/x-7z-compressed",
            "image/",
            "audio/",
            "video/",
        )

        if any(content_type.startswith(prefix) for prefix in binary_types):
            return {
                "accepted": False,
                "status": "quarantined",
                "reason": "binary_content_type",
                "content_type": content_type,
            }

        sample = content[:8192]

        if b"\x00" in sample:
            return {
                "accepted": False,
                "status": "quarantined",
                "reason": "binary_content_detected",
                "content_type": content_type,
            }

        try:
            sample.decode("utf-8")
        except UnicodeDecodeError:
            return {
                "accepted": False,
                "status": "quarantined",
                "reason": "invalid_utf8_content",
                "content_type": content_type,
            }

        return {
            "accepted": True,
            "status": "accepted",
            "reason": "text_content",
            "content_type": content_type,
        }

    def extract_text(
        self,
        observation,
        content,
        max_characters=12000,
    ):
        """
        Convert retrieved content into bounded processing input.

        The extracted text is returned for analysis but is not written
        into Xyfuss memory by this method.
        """

        if not isinstance(observation, dict):
            raise TypeError(
                "observation must be a dictionary."
            )

        if not isinstance(content, (bytes, str)):
            raise TypeError(
                "content must be bytes or str."
            )

        max_characters = int(max_characters)

        if max_characters <= 0:
            raise ValueError(
                "max_characters must be greater than zero."
            )

        if isinstance(content, bytes):
            text = content.decode(
                "utf-8",
                errors="replace",
            )
        else:
            text = content

        text = str(text)

        extracted = text[:max_characters]

        result = {
            "available": bool(extracted.strip()),
            "characters": len(extracted),
            "truncated": len(text) > max_characters,
            "text": extracted,
            "source": observation.get(
                "source",
                {},
            ),
        }

        return result

    def clean_extracted_text(
        self,
        extracted,
        max_characters=12000,
    ):
        """
        Convert bounded HTML/text input into cleaner analysis text.

        This prepares content for downstream processing. It does not
        store the content in Xyfuss memory.

        Known non-content HTML regions are excluded structurally so
        navigation, headers, footers, sidebars, and forms do not become
        downstream requirement candidates.
        """

        if not isinstance(extracted, dict):
            raise TypeError(
                "extracted must be a dictionary."
            )

        raw_text = str(
            extracted.get("text", "")
        )

        max_characters = int(max_characters)

        if max_characters <= 0:
            raise ValueError(
                "max_characters must be greater than zero."
            )

        import re
        from html.parser import HTMLParser

        class ContentParser(HTMLParser):
            SKIP_TAGS = {
                "script",
                "style",
                "noscript",
                "nav",
                "header",
                "footer",
                "aside",
                "form",
            }

            def __init__(self):
                super().__init__()
                self.parts = []
                self.skip_depth = 0

            def handle_starttag(self, tag, attrs):
                if self.skip_depth:
                    self.skip_depth += 1
                    return

                if tag.lower() in self.SKIP_TAGS:
                    self.skip_depth = 1

            def handle_startendtag(self, tag, attrs):
                if not self.skip_depth:
                    self.parts.append(" ")

            def handle_endtag(self, tag):
                if self.skip_depth:
                    self.skip_depth -= 1

            def handle_data(self, data):
                if not self.skip_depth:
                    self.parts.append(data)

        parser = ContentParser()

        # Parse HTML structurally when HTML markup is present.
        # Plain text keeps the existing normalization path.
        if re.search(r"<[A-Za-z][^>]*>", raw_text):
            parser.feed(raw_text)
            parser.close()
            cleaned = " ".join(parser.parts)
        else:
            cleaned = raw_text

        # Normalize whitespace.
        cleaned = re.sub(
            r"\s+",
            " ",
            cleaned,
        ).strip()

        truncated = len(cleaned) > max_characters
        cleaned = cleaned[:max_characters]

        return {
            "available": bool(cleaned),
            "characters": len(cleaned),
            "truncated": truncated,
            "text": cleaned,
            "source": extracted.get("source", {}),
        }

    def extract_json_ld(self, observation, content, max_records=50):
        """
        Extract Schema.org JSON-LD records from retrieved HTML.

        Structured data is returned for downstream analysis only. This method
        does not decide whether the information is true, legitimate, or safe,
        and it does not write anything into Xyfuss memory.
        """
        import json
        import re

        if not isinstance(observation, dict):
            raise TypeError("observation must be a dictionary.")

        if not isinstance(content, (bytes, str)):
            raise TypeError("content must be bytes or str.")

        max_records = int(max_records)
        if max_records <= 0:
            raise ValueError("max_records must be greater than zero.")

        if isinstance(content, bytes):
            raw_text = content.decode("utf-8", errors="replace")
        else:
            raw_text = str(content)

        blocks = re.findall(
            r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>'
            r'(.*?)'
            r'</script>',
            raw_text,
            flags=re.IGNORECASE | re.DOTALL,
        )

        records = []

        for block in blocks:
            if len(records) >= max_records:
                break

            try:
                parsed = json.loads(block.strip())
            except (TypeError, ValueError, json.JSONDecodeError):
                continue

            if isinstance(parsed, list):
                candidates = parsed
            else:
                candidates = [parsed]

            for candidate in candidates:
                if len(records) >= max_records:
                    break

                if isinstance(candidate, dict):
                    records.append(candidate)

        return {
            "available": bool(records),
            "records": records,
            "record_count": len(records),
            "source": observation.get("source", {}),
        }

    def status(self):
        return {
            "version": self.VERSION,
            "observations": len(self.observations),
            "has_last_observation": (
                self.last_observation is not None
            ),
        }
