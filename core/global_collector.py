from datetime import datetime
import http.client
import ipaddress
import socket
from urllib.parse import urlparse
from urllib.request import (
    HTTPHandler,
    HTTPSHandler,
    HTTPRedirectHandler,
    ProxyHandler,
    Request,
    build_opener,
)
from urllib.error import HTTPError, URLError


def _resolve_and_validate_public_url(url):
    """Return a parsed URL and the exact public IP addresses validated."""
    parsed = urlparse(str(url or "").strip())

    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https"}:
        raise ValueError("Only HTTP and HTTPS URLs are allowed.")

    if not parsed.hostname:
        raise ValueError("URL must contain a hostname.")

    if parsed.username is not None or parsed.password is not None:
        raise ValueError("URLs containing embedded credentials are rejected.")

    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError("URL contains an invalid port.") from exc

    expected_port = 443 if scheme == "https" else 80
    if port is not None and port != expected_port:
        raise ValueError("Only standard HTTP and HTTPS ports are allowed.")

    host = parsed.hostname.rstrip(".").lower()
    if host == "localhost" or host.endswith(".localhost"):
        raise ValueError("Localhost destinations are not allowed.")

    try:
        addresses = tuple(dict.fromkeys(
            item[4][0]
            for item in socket.getaddrinfo(
                host,
                port or expected_port,
                type=socket.SOCK_STREAM,
            )
        ))
    except (OSError, ValueError) as exc:
        raise ValueError("Could not safely resolve the URL hostname.") from exc

    if not addresses:
        raise ValueError("URL hostname did not resolve to an address.")

    for address in addresses:
        try:
            ip = ipaddress.ip_address(address.split("%", 1)[0])
        except ValueError as exc:
            raise ValueError("URL resolved to an invalid IP address.") from exc

        if not ip.is_global:
            raise ValueError(
                "URL resolves to a non-public IP address; request rejected."
            )

    return parsed, addresses


def _validate_public_url(url):
    """Reject non-public destinations before fetching a web URL."""
    parsed, _addresses = _resolve_and_validate_public_url(url)
    return parsed


class _PinnedConnectionMixin:
    """Connect only to IP addresses validated for the current request."""

    def __init__(self, host, *, pinned_addresses, **kwargs):
        super().__init__(host, **kwargs)

        self._pinned_addresses = tuple(pinned_addresses)
        if not self._pinned_addresses:
            raise OSError("No validated destination addresses are available.")

        # HTTPConnection.connect() uses this callable for TCP connections.
        self._create_connection = self._create_pinned_connection

    def _create_pinned_connection(self, address, timeout, source_address):
        errors = []

        for ip_address_text in self._pinned_addresses:
            try:
                # The hostname has already been resolved and validated.
                # Only a numeric IP is supplied to socket.create_connection.
                return socket.create_connection(
                    (ip_address_text, address[1]),
                    timeout,
                    source_address,
                )
            except OSError as exc:
                errors.append(exc)

        if errors:
            raise errors[-1]

        raise OSError("No validated destination address was attempted.")


class _PinnedHTTPConnection(
    _PinnedConnectionMixin,
    http.client.HTTPConnection,
):
    """HTTP connection pinned to previously validated IP addresses."""


class _PinnedHTTPSConnection(
    _PinnedConnectionMixin,
    http.client.HTTPSConnection,
):
    """HTTPS connection pinned to IPs while retaining the original hostname."""


class _PinnedHTTPHandler(HTTPHandler):
    """Validate and pin every HTTP request destination."""

    def http_open(self, req):
        _parsed, addresses = _resolve_and_validate_public_url(
            req.full_url
        )
        return self.do_open(
            _PinnedHTTPConnection,
            req,
            pinned_addresses=addresses,
        )


class _PinnedHTTPSHandler(HTTPSHandler):
    """Validate and pin every HTTPS destination without losing TLS checks."""

    def https_open(self, req):
        _parsed, addresses = _resolve_and_validate_public_url(
            req.full_url
        )
        return self.do_open(
            _PinnedHTTPSConnection,
            req,
            context=self._context,
            pinned_addresses=addresses,
        )


class _SafeRedirectHandler(HTTPRedirectHandler):
    """Validate each redirect before urllib follows it."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _validate_public_url(newurl)
        return super().redirect_request(
            req, fp, code, msg, headers, newurl
        )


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
            _validate_public_url(url)
            opener = build_opener(
                ProxyHandler({}),
                _PinnedHTTPHandler(),
                _PinnedHTTPSHandler(),
                _SafeRedirectHandler(),
            )
            with opener.open(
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

    def extract_links(self, observation, content, max_links=100):
        """
        Extract bounded HTTP(S) links from retrieved HTML.

        Link observations support downstream investigation only. They do
        not establish that a destination is safe, functional, legitimate,
        or an actionable application process.
        """
        from html import unescape
        from html.parser import HTMLParser
        from urllib.parse import urljoin, urlparse

        if not isinstance(observation, dict):
            raise TypeError("observation must be a dictionary.")

        if not isinstance(content, (bytes, str)):
            raise TypeError("content must be bytes or str.")

        max_links = int(max_links)
        if max_links <= 0:
            raise ValueError("max_links must be greater than zero.")

        if isinstance(content, bytes):
            raw_text = content.decode("utf-8", errors="replace")
        else:
            raw_text = str(content)

        source = observation.get("source", {})
        if not isinstance(source, dict):
            source = {}

        base_url = str(source.get("url", "")).strip()
        base_parsed = urlparse(base_url)

        if (
            base_parsed.scheme.lower() not in {"http", "https"}
            or not base_parsed.hostname
            or base_parsed.username is not None
            or base_parsed.password is not None
        ):
            return {
                "available": False,
                "links": [],
                "link_count": 0,
                "truncated": False,
                "source": source,
            }

        class LinkParser(HTMLParser):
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
                super().__init__(convert_charrefs=True)
                self.links = []
                self.skip_stack = []
                self.active_link = None

            def handle_starttag(self, tag, attrs):
                tag = tag.lower()
                attrs = dict(attrs)

                if self.skip_stack:
                    self.skip_stack.append(
                        tag if tag in self.SKIP_TAGS else None
                    )
                    return

                if tag in self.SKIP_TAGS:
                    self.skip_stack.append(tag)
                    return

                if tag == "a" and self.active_link is None:
                    self.active_link = {
                        "href": attrs.get("href", ""),
                        "parts": [],
                    }

            def handle_startendtag(self, tag, attrs):
                # Self-closing elements cannot contribute link text.
                return

            def handle_endtag(self, tag):
                tag = tag.lower()

                if self.skip_stack:
                    for index in range(len(self.skip_stack) - 1, -1, -1):
                        if self.skip_stack[index] == tag:
                            del self.skip_stack[index:]
                            break
                    return

                if tag == "a" and self.active_link is not None:
                    href = self.active_link["href"]
                    label = " ".join(self.active_link["parts"])
                    self.links.append((href, label))
                    self.active_link = None

            def handle_data(self, data):
                if (
                    not self.skip_stack
                    and self.active_link is not None
                ):
                    self.active_link["parts"].append(data)

        parser = LinkParser()
        parser.feed(raw_text)
        parser.close()

        import re

        candidates = []
        seen = set()

        for href, label in parser.links:
            href = unescape(str(href or "")).strip()
            label = " ".join(unescape(str(label or "")).split())

            if not href or not label:
                continue

            resolved = urljoin(base_url, href)
            parsed = urlparse(resolved)

            if (
                parsed.scheme.lower() not in {"http", "https"}
                or not parsed.hostname
                or parsed.username is not None
                or parsed.password is not None
            ):
                continue

            # Reject malformed ports without performing network requests.
            try:
                parsed.port
            except ValueError:
                continue

            resolved = parsed.geturl()
            key = (label, resolved)

            if key in seen:
                continue

            seen.add(key)

            label_lower = label.lower()
            path = urlparse(resolved).path.rstrip("/").lower()

            explicit_application_label = bool(
                re.search(
                    r"\\b(?:apply(?:\\s+now)?"
                    r"(?:\\s+for\\s+(?:this\\s+)?(?:job|role))?"
                    r"|application\\s+form"
                    r"|submit\\s+(?:your\\s+)?application)\\b",
                    label_lower,
                )
            )
            application_route = path.endswith(
                ("/apply", "/application")
            )

            application_priority = (
                0
                if explicit_application_label or application_route
                else 1
            )

            candidates.append({
                "text": label[:500],
                "url": resolved[:2048],
                "application_priority": application_priority,
            })

        # Prefer explicit application destinations while retaining the
        # original order within each priority group.
        candidates.sort(
            key=lambda item: item["application_priority"]
        )

        truncated = len(candidates) > max_links
        links = [
            {
                "text": item["text"],
                "url": item["url"],
            }
            for item in candidates[:max_links]
        ]

        return {
            "available": bool(links),
            "links": links,
            "link_count": len(links),
            "truncated": truncated,
            "source": source,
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

            pending = list(candidates)

            while pending and len(records) < max_records:
                candidate = pending.pop(0)

                if not isinstance(candidate, dict):
                    continue

                graph = candidate.get("@graph")
                if isinstance(graph, list):
                    pending[0:0] = graph
                    continue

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
