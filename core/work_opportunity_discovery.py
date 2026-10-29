import hashlib
import re
from datetime import datetime
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse, urldefrag

from core.work_opportunity_lane_classifier import WorkOpportunityLaneClassifier
from core.work_opportunity_source_classifier import WorkOpportunitySourceClassifier
from core.work_opportunity_type_classifier import WorkOpportunityTypeClassifier
from core.work_requirement_investigator import WorkRequirementInvestigator


class WorkOpportunityDiscovery:
    """
    Controlled bridge between public opportunity URLs and WorkHunter.

    Responsibilities:
    - accept explicit public opportunity URLs
    - collect pages through GlobalCollector
    - extract bounded text
    - classify application/direct indicators
    - build WorkHunter candidates

    This layer does not apply for work, accept contracts,
    contact external parties, spend money, or register opportunities.
    """

    VERSION = 1
    MAX_INDEX_CHILD_URLS = 50

    class _OpportunityLinkParser(HTMLParser):
        """Extract anchor href values from already-collected HTML."""

        def __init__(self):
            super().__init__()
            self.hrefs = []

        def handle_starttag(self, tag, attrs):
            if tag.lower() != "a":
                return

            for name, value in attrs:
                if name.lower() == "href" and value:
                    self.hrefs.append(value)
                    break

    @classmethod
    def _extract_opportunity_links(cls, observation, parent_url):
        """Extract bounded, normalized child opportunity URLs from an index."""
        content = observation.get("content", b"")
        if not content:
            return []

        if isinstance(content, bytes):
            html = content.decode("utf-8", errors="replace")
        else:
            html = str(content)

        parser = cls._OpportunityLinkParser()
        parser.feed(html)

        parent = urldefrag(str(parent_url))[0]
        parent_parts = urlparse(parent)
        parent_host = parent_parts.netloc.lower()

        ignored_path_fragments = (
            "/login",
            "/signin",
            "/sign-in",
            "/signup",
            "/sign-up",
            "/register",
            "/account",
            "/privacy",
            "/terms",
            "/contact",
            "/about",
        )

        candidates = []
        seen = set()

        for href in parser.hrefs:
            href = str(href).strip()
            if not href:
                continue

            lowered = href.lower()
            if (
                lowered.startswith("#")
                or lowered.startswith("mailto:")
                or lowered.startswith("javascript:")
                or lowered.startswith("tel:")
                or lowered.startswith("data:")
            ):
                continue

            child_url = urldefrag(urljoin(parent, href))[0]
            child_parts = urlparse(child_url)

            if child_parts.scheme not in {"http", "https"}:
                continue

            if child_url == parent:
                continue

            path = child_parts.path.lower()
            if any(fragment in path for fragment in ignored_path_fragments):
                continue

            normalized = child_url.rstrip("/")
            if normalized in seen:
                continue

            seen.add(normalized)

            score = 0
            opportunity_fragments = (
                "/job/",
                "/jobs/",
                "/position/",
                "/positions/",
                "/vacancy/",
                "/vacancies/",
                "/opportunity/",
                "/opportunities/",
                "/gig/",
                "/bounty/",
                "/project/",
                "/projects/",
                "/role/",
                "/roles/",
            )

            opportunity_path = any(
                fragment in path
                for fragment in opportunity_fragments
            )
            same_host = child_parts.netloc.lower() == parent_host

            if opportunity_path:
                score += 3

            if same_host:
                score += 1
            elif not opportunity_path:
                continue

            if child_parts.query:
                score += 1

            candidates.append((score, normalized))

        candidates.sort(key=lambda item: (-item[0], item[1]))
        return [
            child_url
            for _, child_url in candidates[:cls.MAX_INDEX_CHILD_URLS]
        ]


    APPLICATION_PATTERNS = (
        r"\bapply\b",
        r"\bapplication\b",
        r"\bsubmit (?:your )?application\b",
        r"\bjob application\b",
        r"\bapply now\b",
        r"\bsubmit (?:a |your )?(?:project )?proposal\b",
        r"\bsubmit (?:a |your )?bid\b",
        r"\bsend (?:your )?(?:project )?offer\b",
        r"\bplace (?:a |your )?bid\b",
    )

    DIRECT_PATTERNS = (
        r"\bcontact us\b",
        r"\bcontact me\b",
        r"\bcontact the client\b",
        r"\bmessage the client\b",
        r"\brequest a quote\b",
        r"\bget a quote\b",
        r"\bhire\b",
    )

    def __init__(
        self,
        collector,
        work_hunter,
        evidence_engine=None,
        lane_classifier=None,
        source_classifier=None,
        requirement_investigator=None,
        opportunity_type_classifier=None,
    ):
        if collector is None:
            raise ValueError("collector is required.")
        if work_hunter is None:
            raise ValueError("work_hunter is required.")

        self.collector = collector
        self.work_hunter = work_hunter
        self.evidence_engine = evidence_engine
        self.lane_classifier = (
            lane_classifier
            if lane_classifier is not None
            else WorkOpportunityLaneClassifier()
        )
        self.source_classifier = (
            source_classifier
            if source_classifier is not None
            else WorkOpportunitySourceClassifier()
        )
        self.requirement_investigator = (
            requirement_investigator
            if requirement_investigator is not None
            else WorkRequirementInvestigator()
        )
        self.opportunity_type_classifier = (
            opportunity_type_classifier
            if opportunity_type_classifier is not None
            else WorkOpportunityTypeClassifier()
        )
        self.discoveries = []
        self.last_discovery = None

    @staticmethod
    def _text(value, default=""):
        if value is None:
            return default
        return str(value).strip()

    @staticmethod
    def _build_requirement_input(
        provider_description="",
        description_provenance="unknown",
        structured_job_description="",
        structured_job_text="",
        page_text="",
    ):
        """Build investigation input without treating search snippets as verified."""
        provider_description = str(provider_description or "").strip()
        structured_job_description = str(
            structured_job_description or ""
        ).strip()
        structured_job_text = str(structured_job_text or "").strip()
        page_text = str(page_text or "").strip()

        if description_provenance == "provider_opportunity" and provider_description:
            return (
                f"{provider_description[:5000]}\n\n"
                f"{structured_job_text[:6000]}\n\n"
                f"{page_text[:3000]}"
            )[:9000]

        if structured_job_text:
            if structured_job_description:
                return (
                    f"{structured_job_description}\n\n"
                    f"{structured_job_text}"
                )[:9000]
            return structured_job_text[:9000]

        if page_text:
            return page_text[:3000]

        if description_provenance == "search_result" and provider_description:
            return (
                "UNVERIFIED SEARCH-RESULT DESCRIPTION — preliminary investigation "
                "input only; not verified job, payment, or legitimacy evidence:\n"
                f"{provider_description[:5000]}"
            )[:9000]

        return ""

    @staticmethod
    def _observation_fingerprint(url, text):
        """Return a stable identity for the analyzed state of an opportunity page."""
        raw = "|".join(
            [
                str(url or "").strip().lower(),
                str(text or ""),
            ]
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _has_existing_observation(self, fingerprint):
        """Return True when this exact analyzed page state was already recorded."""
        if self.evidence_engine is None:
            return False

        for record in self.evidence_engine.get_records():
            supporting_evidence = record.get("supporting_evidence", {})
            if not isinstance(supporting_evidence, dict):
                continue

            if (
                supporting_evidence.get("observation_fingerprint")
                == fingerprint
            ):
                return True

        return False

    @staticmethod
    def _match_patterns(text, patterns):
        lowered = str(text or "").lower()
        return any(
            re.search(pattern, lowered, flags=re.IGNORECASE)
            for pattern in patterns
        )

    @staticmethod
    def _canonical_skills_from_classification(classification):
        if not isinstance(classification, dict):
            return []

        evidence = classification.get("evidence", {})
        if not isinstance(evidence, dict):
            return []

        capability_matches = evidence.get("xyfuss_capability", [])
        if not isinstance(capability_matches, list):
            return []

        skill_map = {
            "data cleaning": "data_cleaning",
            "data cleanup": "data_cleaning",
            "data cleansing": "data_cleaning",
            "dataset cleaning": "data_cleaning",
            "dataset cleansing": "data_cleaning",
            "data validation": "data_validation",
            "data verification": "data_validation",
            "dataset validation": "data_validation",
            "data reconciliation": "data_validation",
            "data quality": "data_quality",
            "data analysis": "data_analysis",
        }

        return sorted(
            {
                skill_map[match]
                for match in capability_matches
                if match in skill_map
            }
        )

    @staticmethod
    def _is_job_posting_type(record_type):
        """Recognize short and fully qualified Schema.org JobPosting types."""
        types = record_type if isinstance(record_type, list) else [record_type]

        for item in types:
            if not isinstance(item, str):
                continue

            normalized = item.strip().rstrip("/")
            type_name = normalized.rsplit("/", 1)[-1].rsplit("#", 1)[-1]

            if type_name == "JobPosting":
                return True

        return False

    @staticmethod
    def _canonical_skills_from_structured_data(structured_data):
        """Normalize explicitly published JobPosting skills conservatively."""
        if not isinstance(structured_data, dict):
            return []

        records = structured_data.get("records", [])
        if not isinstance(records, list):
            return []

        skill_map = {
            "data cleaning": "data_cleaning",
            "data cleansing": "data_cleaning",
            "dataset cleaning": "data_cleaning",
            "dataset cleansing": "data_cleaning",
            "data validation": "data_validation",
            "data verification": "data_validation",
            "dataset validation": "data_validation",
            "data reconciliation": "data_validation",
            "data quality": "data_quality",
            "data analysis": "data_analysis",
        }

        normalized = set()

        for record in records:
            if not isinstance(record, dict):
                continue

            record_type = record.get("@type")
            is_job_posting = WorkOpportunityDiscovery._is_job_posting_type(
                record_type
            )

            if not is_job_posting:
                continue

            structured_skills = record.get("skills", [])

            if isinstance(structured_skills, str):
                structured_skills = [structured_skills]
            elif not isinstance(structured_skills, list):
                continue

            for skill in structured_skills:
                normalized_text = str(skill).strip().lower()

                if normalized_text in skill_map:
                    normalized.add(skill_map[normalized_text])

        return sorted(normalized)

    @staticmethod
    def _canonical_skills_from_requirements(requirement_specification):
        """Normalize explicitly observed task requirements into canonical skills."""
        if not isinstance(requirement_specification, dict):
            return []

        tasks = requirement_specification.get("requested_tasks", [])
        if not isinstance(tasks, list):
            return []

        skill_patterns = {
            "data_extraction": (
                "\\bextract(?:ing)?\\s+(?:data|information)",
                "\\bdata\\s+extraction\\b",
            ),
            "data_cleaning": (
                "\\bclean(?:ing)?\\b.{0,40}\\b(?:data|datasets?)\\b",
                "\\bdata\\s+clean(?:ing|up|sing)?\\b",
            ),
            "data_validation": (
                "\\bvalidat(?:e|ing|ion)\\b.{0,40}\\b(?:data|datasets?)\\b",
                "\\bdata\\s+validation\\b",
            ),
            "data_analysis": (
                "\\banaly(?:ze|se|zing|sis)\\b.{0,40}\\b(?:data|datasets?)\\b",
                "\\bdata\\s+analysis\\b",
            ),

            "debugging": (
                r"\bdebug(?:ging)?\b.{0,60}\b(?:python|code|script|software|program|application|app|api|repository|repo|bug|issue)\b",
                r"\b(?:python|code|script|software|program|application|app|api|repository|repo|bug|issue)\b.{0,60}\bdebug(?:ging)?\b",
            ),
            "bug_fixing": (
                r"\bbug\s+fix(?:ing)?\b",
                r"\b(?:fix|fixing|repair|repairing|resolve|resolving)\b.{0,50}\b(?:bugs?|errors?|issues?|defects?|crashes?|exceptions?|code|script|software|python)\b",
            ),
            "testing": (
                r"\b(?:unit|integration|regression|automated|software|code)\s+tests?\b",
                r"\btest(?:ing)?\s+(?:the\s+)?(?:code|script|software|python|api|application|app|function|module|repository|repo)\b",
                r"\bwrite\s+tests?\b",
            ),
            "software_development": (
                r"\b(?:develop|developing|development|implement|implementing|refactor|refactoring|program|programming|code|coding)\b.{0,60}\b(?:software|code|script|feature|application|app|api|repository|repo|program|function|module|python|website|web\s+app)\b",
                r"\b(?:write|create|build)\b.{0,40}\b(?:python\s+)?(?:script|program|api|application|app|feature|website|software)\b",
            ),
            "repository_analysis": (
                r"\b(?:analy[sz]e|review|inspect|audit|examine)\b.{0,50}\b(?:repository|repo|codebase|source\s+code|code)\b",
                r"\b(?:repository|repo|codebase|source\s+code)\b.{0,50}\b(?:analysis|analy[sz]e|review|inspect|audit|examine)\b",
            ),
        }

        normalized = set()
        for task in tasks:
            task_text = str(task).strip().lower()
            if not task_text:
                continue

            for skill, patterns in skill_patterns.items():
                if any(re.search(pattern, task_text) for pattern in patterns):
                    normalized.add(skill)

        return sorted(normalized)

    @staticmethod
    def _structured_job_description(structured_data, max_chars=5000):
        """Return the source-published JobPosting description for investigation."""
        if not isinstance(structured_data, dict):
            return ""

        records = structured_data.get("records", [])
        if not isinstance(records, list):
            return ""

        descriptions = []

        for record in records:
            if not isinstance(record, dict):
                continue

            record_type = record.get("@type")
            is_job_posting = WorkOpportunityDiscovery._is_job_posting_type(
                record_type
            )

            if not is_job_posting:
                continue

            description = record.get("description")
            if not description:
                continue

            description = re.sub(
                r"<[^>]+>",
                " ",
                str(description),
            )
            description = " ".join(description.split())

            if description:
                descriptions.append(description)

        return "\n\n".join(descriptions)[:max_chars]

    @staticmethod
    def _structured_compensation(structured_data):
        """Normalize compensation explicitly published in JobPosting data."""
        unknown = {
            "status": "unknown",
            "amount_min": None,
            "amount_max": None,
            "currency": None,
            "basis": None,
            "source": "schema.org/JobPosting.baseSalary",
            "observed_text": None,
        }

        if not isinstance(structured_data, dict):
            return unknown

        records = structured_data.get("records", [])
        if not isinstance(records, list):
            return unknown

        for record in records:
            if not isinstance(record, dict):
                continue

            record_type = record.get("@type")
            is_job_posting = WorkOpportunityDiscovery._is_job_posting_type(
                record_type
            )

            if not is_job_posting:
                continue

            salary = record.get("baseSalary")
            if not isinstance(salary, dict):
                continue

            currency = salary.get("currency")
            currency = (
                str(currency).strip().upper()
                if currency and str(currency).strip()
                else None
            )

            value = salary.get("value")
            unit = None
            amount = None
            minimum = None
            maximum = None

            if isinstance(value, dict):
                amount = value.get("value")
                minimum = value.get("minValue")
                maximum = value.get("maxValue")
                unit = value.get("unitText")
            else:
                amount = value

            def normalize_number(raw):
                if raw is None or isinstance(raw, bool):
                    return None
                try:
                    number = float(raw)
                except (TypeError, ValueError, OverflowError):
                    return None
                if number != number or number in (
                    float("inf"),
                    float("-inf"),
                ):
                    return None
                return number if number >= 0 else None

            amount = normalize_number(amount)
            minimum = normalize_number(minimum)
            maximum = normalize_number(maximum)

            if minimum is None and amount is not None:
                minimum = amount
            if maximum is None and amount is not None:
                maximum = amount

            if minimum is None and maximum is None:
                return unknown

            if (
                minimum is not None
                and maximum is not None
                and minimum > maximum
            ):
                return unknown

            basis = None
            if unit and str(unit).strip():
                normalized_unit = str(unit).strip().lower()
                basis_map = {
                    "hour": "hourly",
                    "hours": "hourly",
                    "day": "daily",
                    "days": "daily",
                    "week": "weekly",
                    "weeks": "weekly",
                    "month": "monthly",
                    "months": "monthly",
                    "year": "yearly",
                    "years": "yearly",
                }
                basis = basis_map.get(
                    normalized_unit,
                    f"per {normalized_unit}",
                )

            if minimum is not None and maximum is not None:
                observed = (
                    str(minimum)
                    if minimum == maximum
                    else f"{minimum} to {maximum}"
                )
            elif minimum is not None:
                observed = f"from {minimum}"
            else:
                observed = f"up to {maximum}"

            if currency:
                observed += f" {currency}"
            if basis:
                observed += f" {basis}"

            supported_currency_codes = {
                "USD", "ZAR", "EUR", "GBP", "AUD", "CAD", "NZD",
            }
            if currency in supported_currency_codes:
                compensation_status = "known"
            elif currency:
                compensation_status = "ambiguous_currency"
            else:
                compensation_status = "unknown_currency"

            return {
                "status": compensation_status,
                "amount_min": minimum,
                "amount_max": maximum,
                "currency": (
                    currency
                    if compensation_status == "known"
                    else None
                ),
                "basis": basis,
                "source": "schema.org/JobPosting.baseSalary",
                "observed_text": observed,
            }

        return unknown

    @staticmethod
    def _page_text_compensation(page_text):
        """Extract compensation explicitly stated in collected page text."""
        unknown = {
            "status": "unknown",
            "amount_min": None,
            "amount_max": None,
            "currency": None,
            "currency_symbol": None,
            "basis": None,
            "source": "collected_job_page_text",
            "observed_text": None,
        }

        if not isinstance(page_text, str) or not page_text.strip():
            return unknown

        text = " ".join(page_text.split())
        currency_token = (
            r"USD|US\s+DOLLARS?|ZAR|SOUTH\s+AFRICAN\s+RAND|"
            r"EUR|GBP|AUD|CAD|NZD|US\$|R\$|£|€|\$|R"
        )
        amount_token = r"\d[\d,]*(?:\.\d+)?"

        pattern = re.compile(
            r"(?<![A-Za-z])(?P<currency>" + currency_token + r")(?![A-Za-z])\s*"
            r"(?P<amount1>" + amount_token + r")"
            r"(?:\s*(?:to|through|[-–—])\s*"
            r"(?P<currency2>" + currency_token + r")?\s*"
            r"(?P<amount2>" + amount_token + r"))?"
            r"(?:\s*(?:per\s+)?"
            r"(?P<basis>hour|hr|day|week|month|year)s?\b)?",
            re.IGNORECASE,
        )

        currency_codes = {
            "USD": "USD",
            "US DOLLAR": "USD",
            "US DOLLARS": "USD",
            "ZAR": "ZAR",
            "SOUTH AFRICAN RAND": "ZAR",
            "EUR": "EUR",
            "GBP": "GBP",
            "AUD": "AUD",
            "CAD": "CAD",
            "NZD": "NZD",
            "US$": "USD",
            "R": "ZAR",
            "£": "GBP",
            "€": "EUR",
        }
        basis_names = {
            "hour": "hourly",
            "hr": "hourly",
            "day": "daily",
            "week": "weekly",
            "month": "monthly",
            "year": "yearly",
        }

        def parse_amount(raw):
            if not raw:
                return None
            try:
                value = float(raw.replace(",", ""))
            except (TypeError, ValueError, OverflowError):
                return None
            if value < 0 or value != value or value in (
                float("inf"),
                float("-inf"),
            ):
                return None
            return value

        for match in pattern.finditer(text):
            first_currency = re.sub(
                r"\s+", " ", match.group("currency").strip().upper()
            )
            second_currency = match.group("currency2")
            if second_currency:
                second_currency = re.sub(
                    r"\s+", " ", second_currency.strip().upper()
                )
                if second_currency != first_currency:
                    continue

            first_amount = parse_amount(match.group("amount1"))
            second_amount = parse_amount(match.group("amount2"))
            if first_amount is None:
                continue

            basis_token = match.group("basis")
            basis = (
                basis_names.get(basis_token.lower())
                if basis_token
                else None
            )

            currency_symbol = (
                first_currency
                if first_currency in {"$", "£", "€", "R", "R$"}
                else None
            )

            # A bare dollar sign is ambiguous across several currencies.
            currency = currency_codes.get(first_currency)
            if first_currency in {"$", "R$"}:
                currency = None

            minimum = first_amount
            maximum = first_amount
            if second_amount is not None:
                minimum = min(first_amount, second_amount)
                maximum = max(first_amount, second_amount)

            return {
                "status": (
                    "known"
                    if currency is not None
                    else "ambiguous_currency"
                ),
                "amount_min": minimum,
                "amount_max": maximum,
                "currency": currency,
                "currency_symbol": currency_symbol,
                "basis": basis,
                "source": "collected_job_page_text",
                "observed_text": match.group(0),
            }

        return unknown

    @staticmethod
    def _assess_geographic_eligibility(structured_data, description=""):
        """Assess South African eligibility using explicit published evidence.

        Remote work or an office location alone does not establish eligibility.
        Explicit South African permission takes precedence over inferred
        restrictions; missing or inconclusive rules remain unknown.
        """
        import re

        if not isinstance(structured_data, dict):
            structured_data = {}

        records = structured_data.get("records", [])
        if not isinstance(records, list):
            records = []

        has_structured_south_africa_permission = False

        for record in records:
            if not isinstance(record, dict):
                continue

            record_type = record.get("@type", [])
            if isinstance(record_type, str):
                record_types = [record_type]
            elif isinstance(record_type, list):
                record_types = record_type
            else:
                continue

            if not WorkOpportunityDiscovery._is_job_posting_type(record_types):
                continue

            requirements = record.get("applicantLocationRequirements", [])
            if isinstance(requirements, (str, dict)):
                requirements = [requirements]
            if not isinstance(requirements, list):
                continue

            for requirement in requirements:
                if isinstance(requirement, str):
                    country_name = requirement
                elif isinstance(requirement, dict):
                    country_name = requirement.get("name", "")
                else:
                    continue

                if (
                    isinstance(country_name, str)
                    and country_name.strip().casefold() == "south africa"
                ):
                    has_structured_south_africa_permission = True

        if not isinstance(description, str):
            description = ""
        text = re.sub(r"\s+", " ", description).strip().casefold()

        south_africa_permission_patterns = (
            r"applicants? based in south africa (?:are )?welcome",
            r"south african applicants? (?:are )?(?:eligible|welcome)",
            r"open to applicants? (?:based )?in south africa",
            r"applicants? (?:may|can) be based in south africa",
            r"remote from south africa",
        )
        has_south_africa_permission = any(
            re.search(pattern, text)
            for pattern in south_africa_permission_patterns
        )
        has_south_africa_permission = (
            has_south_africa_permission
            or has_structured_south_africa_permission
        )

        restriction_patterns = (
            r"\b(?:within|in) the eu only\b",
            r"\b(?:within|in) the eea(?:/| or )uk only\b",
            r"\b(?:eea/uk|eea or uk)[- ]only\b",
            r"\b(?:eea|uk) applicants only\b",
            r"\b(?:eea|uk) residents only\b",
            r"\b(?:within|in) eu only\b",
            r"\beu[- ]only\b",
            r"\beu residents only\b",
            r"\beu applicants only\b",
            r"\brestricted to (?:the )?eu "
            r"(?:residents|applicants) only\b",
            r"\bremote(?:ly)? within the eu\b",
            r"\bapplicants? must (?:be based|reside|live) in "
            r"(?:germany or switzerland|switzerland or germany)\b",
            r"\bmust (?:be based|reside|live) in "
            r"(?:germany or switzerland|switzerland or germany)\b",
            r"\bonly applicants? (?:based|residing|living) in "
            r"(?:germany or switzerland|switzerland or germany)\b",
        )
        has_geographic_restriction = any(
            re.search(pattern, text)
            for pattern in restriction_patterns
        )

        if has_south_africa_permission and has_geographic_restriction:
            return "unknown"
        if has_geographic_restriction:
            return "ineligible"
        if has_south_africa_permission:
            return "eligible"

        return "unknown"

    @staticmethod
    def _structured_job_text(structured_data, max_chars=6000):
        """
        Build bounded analysis text from observed Schema.org JobPosting data.

        Structured metadata is treated as source-published information only.
        It is not treated as verified, legitimate, or safe.
        """
        if not isinstance(structured_data, dict):
            return ""

        records = structured_data.get("records", [])
        if not isinstance(records, list):
            return ""

        sections = []

        for record in records:
            if not isinstance(record, dict):
                continue

            record_type = record.get("@type")
            is_job_posting = WorkOpportunityDiscovery._is_job_posting_type(
                record_type
            )

            if not is_job_posting:
                continue

            lines = []

            title = record.get("title")
            if title:
                lines.append(f"Structured job title: {title}")

            description = record.get("description")
            if description:
                description = re.sub(
                    r"<[^>]+>",
                    " ",
                    str(description),
                )
                description = " ".join(description.split())
                if description:
                    lines.append(
                        f"Structured job description: {description}"
                    )

            employment_type = record.get("employmentType")
            if employment_type:
                if isinstance(employment_type, list):
                    employment_type = ", ".join(
                        str(item) for item in employment_type
                    )
                lines.append(
                    f"Structured employment type: {employment_type}"
                )

            location_type = record.get("jobLocationType")
            if location_type:
                lines.append(
                    f"Structured location type: {location_type}"
                )

            date_posted = record.get("datePosted")
            if date_posted:
                lines.append(
                    f"Structured date posted: {date_posted}"
                )

            valid_through = record.get("validThrough")
            if valid_through:
                lines.append(
                    f"Structured valid through: {valid_through}"
                )

            date_modified = record.get("dateModified")
            if date_modified:
                lines.append(
                    f"Structured date modified: {date_modified}"
                )

            closing_date = record.get("closingDate")
            if closing_date:
                lines.append(
                    f"Structured closing date: {closing_date}"
                )

            direct_apply = record.get("directApply")
            if direct_apply is not None:
                lines.append(
                    f"Structured direct apply: {direct_apply}"
                )

            organization = record.get("hiringOrganization")
            if isinstance(organization, dict):
                organization_name = organization.get("name")
                if organization_name:
                    lines.append(
                        f"Structured hiring organization: "
                        f"{organization_name}"
                    )

            salary = record.get("baseSalary")
            if isinstance(salary, dict):
                salary_currency = salary.get("currency")
                salary_value = salary.get("value")

                if isinstance(salary_value, dict):
                    salary_amount = salary_value.get("value")
                    salary_unit = salary_value.get("unitText")
                else:
                    salary_amount = salary_value
                    salary_unit = None

                if salary_amount is not None:
                    salary_text = f"{salary_amount}"

                    if salary_currency:
                        salary_text = (
                            f"{salary_text} {salary_currency}"
                        )

                    if salary_unit:
                        salary_text = (
                            f"{salary_text} per {salary_unit.lower()}"
                        )

                    lines.append(
                        f"Structured compensation: {salary_text}"
                    )

            structured_skills = record.get("skills")
            if structured_skills:
                if isinstance(structured_skills, list):
                    structured_skills = ", ".join(
                        str(item) for item in structured_skills
                    )

                lines.append(
                    f"Structured skills: {structured_skills}"
                )

            job_url = record.get("url")
            if job_url:
                lines.append(
                    f"Structured job URL: {job_url}"
                )

            applicant_locations = record.get(
                "applicantLocationRequirements"
            )

            if isinstance(applicant_locations, list):
                location_names = []

                for location in applicant_locations:
                    if isinstance(location, dict):
                        name = location.get("name")
                        if name:
                            location_names.append(str(name))

                if location_names:
                    preview = location_names[:20]
                    location_text = ", ".join(preview)

                    if len(location_names) > len(preview):
                        location_text += (
                            f" ... ({len(location_names)} locations total)"
                        )

                    lines.append(
                        "Structured applicant locations: "
                        + location_text
                    )

            if lines:
                sections.append("\n".join(lines))

        return "\n\n".join(sections)[:max_chars]

    def classify_application_mode(self, text, links=None):
        """
        Classify application language and explicitly labelled application links.

        Link observations do not prove that a destination works or that
        an opportunity is legitimate.
        """
        import re

        application = self._match_patterns(
            text,
            self.APPLICATION_PATTERNS,
        )
        direct = self._match_patterns(
            text,
            self.DIRECT_PATTERNS,
        )

        application_link_evidence = []
        explicit_link_patterns = (
            r"\bapply\b",
            r"\bapply\s+now\b",
            r"\bapply\s+for\s+(?:this\s+)?(?:job|role)\b",
            r"\bsubmit\s+(?:your\s+)?application\b",
            r"\bstart\s+(?:your\s+)?application\b",
            r"\bapplication\s+form\b",
        )

        if isinstance(links, list):
            for link in links:
                if not isinstance(link, dict):
                    continue

                label = str(link.get("text", "")).strip()
                target_url = str(link.get("url", "")).strip()
                if not label or not target_url:
                    continue

                if any(
                    re.search(pattern, label, flags=re.IGNORECASE)
                    for pattern in explicit_link_patterns
                ):
                    application_link_evidence.append({
                        "text": label[:500],
                        "url": target_url[:2048],
                    })

                if len(application_link_evidence) >= 10:
                    break

        application_link_observed = bool(application_link_evidence)
        application_path_observed = (
            application or application_link_observed
        )

        if application_path_observed and direct:
            mode = "mixed_or_unclear"
        elif application_path_observed:
            mode = "application"
        elif direct:
            mode = "direct_or_no_application"
        else:
            mode = "unknown"

        return {
            "mode": mode,
            "application_indicator": application,
            "direct_indicator": direct,
            "application_link_observed": application_link_observed,
            "application_link_evidence": application_link_evidence,
        }

    @staticmethod
    def _parse_opportunity_date(value):
        """Parse a source-published opportunity date without guessing."""
        if value is None:
            return None

        raw = str(value).strip()
        if not raw:
            return None

        normalized = raw
        if normalized.endswith("Z"):
            normalized = normalized[:-1] + "+00:00"

        try:
            return datetime.fromisoformat(normalized)
        except ValueError:
            try:
                return datetime.strptime(raw, "%Y-%m-%d").replace(
                    hour=0,
                    minute=0,
                    second=0,
                    microsecond=0,
                )
            except ValueError:
                return None

    @staticmethod
    def _comparison_datetime(value):
        """Return a comparable datetime without inventing timezone data."""
        if value is None:
            return None

        if value.tzinfo is not None and value.utcoffset() is not None:
            return value.astimezone().replace(tzinfo=None)

        return value

    def assess_temporal_availability(
        self,
        text,
        structured_data=None,
        collected_at=None,
        stale_after_days=90,
    ):
        """
        Combine temporal and textual evidence about opportunity freshness
        and current availability.

        HTTP reachability is not treated as proof that an opportunity is
        currently available. Missing dates are preserved as unknown rather
        than guessed.
        """
        structured_data = (
            structured_data
            if isinstance(structured_data, dict)
            else {}
        )

        temporal_records = []
        records = structured_data.get("records", [])

        if isinstance(records, list):
            for record in records:
                if not isinstance(record, dict):
                    continue

                for field in (
                    "datePosted",
                    "dateModified",
                    "validThrough",
                    "closingDate",
                ):
                    parsed = self._parse_opportunity_date(
                        record.get(field)
                    )
                    if parsed is not None:
                        temporal_records.append(
                            {
                                "field": field,
                                "raw": record.get(field),
                                "value": parsed,
                            }
                        )

        reference_time = self._parse_opportunity_date(
            collected_at
        )
        if reference_time is None:
            reference_time = datetime.now()

        reference_time = self._comparison_datetime(reference_time)

        posted_dates = [
            item["value"]
            for item in temporal_records
            if item["field"] == "datePosted"
        ]
        modified_dates = [
            item["value"]
            for item in temporal_records
            if item["field"] == "dateModified"
        ]
        closing_dates = [
            item["value"]
            for item in temporal_records
            if item["field"] in {"validThrough", "closingDate"}
        ]

        posted_date = (
            max(posted_dates)
            if posted_dates
            else None
        )
        modified_date = (
            max(modified_dates)
            if modified_dates
            else None
        )
        closing_date = (
            min(closing_dates)
            if closing_dates
            else None
        )

        posted_date = self._comparison_datetime(posted_date)
        modified_date = self._comparison_datetime(modified_date)
        closing_date = self._comparison_datetime(closing_date)

        text_availability = self.classify_availability(text)

        freshness_status = "unknown"
        age_days = None
        freshness_basis = None

        freshness_date = modified_date or posted_date

        if freshness_date is not None:
            age_seconds = (
                reference_time - freshness_date
            ).total_seconds()

            if age_seconds >= 0:
                age_days = age_seconds / 86400

                if age_days <= 30:
                    freshness_status = "fresh"
                elif age_days <= float(stale_after_days):
                    freshness_status = "aging"
                else:
                    freshness_status = "stale"

                freshness_basis = (
                    "dateModified"
                    if modified_date is not None
                    else "datePosted"
                )

        current_availability = "unknown"
        availability_basis = []

        if text_availability["expired_indicator"]:
            current_availability = "expired"
            availability_basis.append("text_expired_indicator")
        elif text_availability["closed_indicator"]:
            current_availability = "closed"
            availability_basis.append("text_closed_indicator")
        elif closing_date is not None:
            if closing_date < reference_time:
                current_availability = "expired"
                availability_basis.append("closing_date_passed")
            else:
                current_availability = "likely_available"
                availability_basis.append("future_closing_date")
        elif text_availability["open_indicator"]:
            current_availability = "likely_available"
            availability_basis.append("text_open_indicator")

        if current_availability in {"unknown", "likely_available"}:
            if freshness_status == "stale":
                current_availability = "stale"
                availability_basis.append("listing_age")

        return {
            "current_availability": current_availability,
            "freshness_status": freshness_status,
            "age_days": age_days,
            "freshness_basis": freshness_basis,
            "availability_basis": availability_basis,
            "date_posted": (
                posted_date.isoformat()
                if posted_date is not None
                else None
            ),
            "date_modified": (
                modified_date.isoformat()
                if modified_date is not None
                else None
            ),
            "closing_date": (
                closing_date.isoformat()
                if closing_date is not None
                else None
            ),
            "valid_through": next(
                (
                    item["value"].isoformat()
                    for item in temporal_records
                    if item["field"] == "validThrough"
                ),
                None,
            ),
            "text_availability_status": text_availability["status"],
            "temporal_evidence": [
                {
                    "field": item["field"],
                    "value": str(item["raw"]),
                }
                for item in temporal_records
            ],
        }

    def classify_availability(self, text):
        """
        Classify observable availability language from a public page.

        This is evidence-based heuristic classification only. It does
        not prove that an opportunity is currently open, legitimate,
        eligible, or still accepting work.
        """
        lowered = str(text or "").lower()

        closed_patterns = (
            r"\bclosed\b",
            r"\bno longer accepting\b",
            r"\bapplications? (?:are|is) closed\b",
            r"\bnot accepting applications\b",
        )

        expired_patterns = (
            r"\bexpired\b",
            r"\bdeadline (?:has )?passed\b",
            r"\bclosing date (?:has )?passed\b",
        )

        open_patterns = (
            r"\bopen\b",
            r"\bcurrently accepting\b",
            r"\baccepting applications\b",
            r"\bapplications? (?:are|is) open\b",
            r"\bnow accepting\b",
        )

        def matches(patterns):
            return any(
                re.search(pattern, lowered, flags=re.IGNORECASE)
                for pattern in patterns
            )

        closed = matches(closed_patterns)
        expired = matches(expired_patterns)
        open_status = matches(open_patterns)

        if expired:
            status = "expired"
        elif closed:
            status = "closed"
        elif open_status:
            status = "open"
        else:
            status = "unknown"

        return {
            "status": status,
            "open_indicator": open_status,
            "closed_indicator": closed,
            "expired_indicator": expired,
        }

    @staticmethod
    def _assess_certificate_requirement(specification):
        """Report certificate requirements only when listing evidence supports them."""
        specification = specification if isinstance(specification, dict) else {}
        dimensions = specification.get("requirements_by_dimension") or {}
        if not isinstance(dimensions, dict):
            dimensions = {}

        requirements = dimensions.get("candidate_requirements") or []
        statements = []

        for requirement in requirements:
            if not isinstance(requirement, dict):
                continue
            if str(requirement.get("status", "")).upper() != "OBSERVED":
                continue
            statement = str(requirement.get("statement") or "").strip()
            if statement:
                statements.append(statement)

        original_request = str(specification.get("original_request") or "").strip()
        if original_request:
            statements.append(original_request)

        text = " ".join(statements).lower()
        normalized = " ".join(text.split())

        not_required_phrases = (
            "no certificate or formal qualification is required",
            "no certificate or formal qualification required",
            "no certificate is required",
            "no certificate required",
            "certificate is not required",
            "certificate not required",
            "without a certificate",
            "without certificate",
            "no certification required",
            "certification is not required",
        )
        required_phrases = (
            "must hold a valid professional certificate",
            "must hold a professional certificate",
            "certificate is required",
            "certificate required",
            "must hold a certificate",
            "must have a certificate",
            "must hold an applicable certificate",
            "certification is required",
            "certification required",
            "must be certified",
        )

        says_not_required = any(
            phrase in normalized for phrase in not_required_phrases
        )
        says_required = any(
            phrase in normalized for phrase in required_phrases
        )

        if says_not_required and says_required:
            status = "unknown"
            basis = "conflicting_listing_statements"
        elif says_not_required:
            status = "not_required"
            basis = "explicit_listing_statement"
        elif says_required:
            status = "required"
            basis = "explicit_listing_statement"
        else:
            status = "unknown"
            basis = "no_explicit_requirement_found"

        return {
            "status": status,
            "basis": basis,
            "evidence": statements,
        }

    def qualify_work_opportunity(
        self,
        requirement_specification,
        opportunity_type_classification=None,
        temporal_availability=None,
        application_mode=None,
    ):
        """
        Decide whether investigated evidence supports a real, understood,
        current, and actionable work opportunity.

        Qualification is intentionally stronger than "this looks like work".
        It does not prove legitimacy, safety, approval, acceptance, or
        execution authorization.

        Required qualification dimensions:
        - explicit opportunity/work evidence
        - sufficient understanding for the opportunity type
        - current availability established by temporal evidence
        - an observable actionable application/direct path

        Missing non-critical details such as payment or deadline do not by
        themselves disqualify a genuine opportunity.
        """
        specification = (
            requirement_specification
            if isinstance(requirement_specification, dict)
            else {}
        )

        tasks = specification.get("requested_tasks") or []
        deliverables = specification.get("required_deliverables") or []
        output_formats = specification.get("output_format") or []
        payment_terms = specification.get("payment_terms") or []
        workload = specification.get("workload") or []
        acceptance_criteria = specification.get("acceptance_criteria") or []
        deadline = specification.get("deadline")
        client_instructions = specification.get("client_instructions") or []
        unknowns = specification.get("unknowns") or []
        investigation_status = str(
            specification.get("investigation_status") or ""
        ).lower()

        signals = []

        if tasks:
            signals.append("requested_tasks")
        if deliverables:
            signals.append("required_deliverables")
        if output_formats:
            signals.append("output_format")
        if payment_terms:
            signals.append("payment_terms")
        if workload:
            signals.append("workload")
        if acceptance_criteria:
            signals.append("acceptance_criteria")
        if deadline:
            signals.append("deadline")
        if client_instructions:
            signals.append("client_instructions")

        original_request = str(
            specification.get("original_request") or ""
        ).lower()

        role_language = any(
            phrase in original_request
            for phrase in (
                "job",
                "role",
                "contractor",
                "contract",
                "freelance",
                "freelancer",
                "position",
                "hiring",
                "employment",
            )
        )

        if role_language:
            signals.append("role_language")

        corroborating_signals = []
        if payment_terms:
            corroborating_signals.append("payment_terms")
        if workload:
            corroborating_signals.append("workload")
        if acceptance_criteria:
            corroborating_signals.append("acceptance_criteria")
        if deadline:
            corroborating_signals.append("deadline")
        if client_instructions:
            corroborating_signals.append("client_instructions")
        if role_language:
            corroborating_signals.append("role_language")

        opportunity_type = str(
            (opportunity_type_classification or {}).get(
                "opportunity_type",
                "",
            )
        )

        requirements_by_dimension = specification.get(
            "requirements_by_dimension"
        )
        if not isinstance(requirements_by_dimension, dict):
            requirements_by_dimension = {}

        certificate_requirement = self._assess_certificate_requirement(
            specification
        )

        employment_condition = (
            requirements_by_dimension.get("employment_condition") or []
        )
        employment_information = (
            requirements_by_dimension.get("employment_information") or []
        )

        employment_evidence = bool(
            employment_condition or employment_information
        )

        if employment_condition:
            signals.append("employment_condition")
        if employment_information:
            signals.append("employment_information")

        # Primary evidence means the page describes an actual opportunity,
        # not merely a topic, explanation, or general information.
        if opportunity_type == "employment":
            has_primary_signal = employment_evidence
        elif opportunity_type == "contract":
            has_primary_signal = bool(
                employment_evidence or tasks or deliverables
            )
        elif opportunity_type == "gig_microtask":
            has_primary_signal = bool(tasks or workload)
        elif opportunity_type == "bounty":
            has_primary_signal = bool(
                tasks or deliverables or acceptance_criteria
            )
        elif opportunity_type == "competition":
            has_primary_signal = bool(
                tasks or deliverables or acceptance_criteria
            )
        elif opportunity_type == "other_legitimate_work":
            candidate_requirements = (
                requirements_by_dimension.get("candidate_requirements")
                or []
            )
            has_observed_requirement = any(
                isinstance(requirement, dict)
                and str(requirement.get("status", "")).upper() == "OBSERVED"
                for requirement in candidate_requirements
            )
            has_primary_signal = bool(
                corroborating_signals or has_observed_requirement
            )
        else:
            has_primary_signal = bool(tasks or deliverables)

        # Understanding must be sufficient for the type of work. The
        # investigator intentionally records missing optional details as
        # unknowns, so qualification does not require every field.
        if opportunity_type == "employment":
            sufficiently_understood = bool(
                employment_evidence
                and (
                    investigation_status in {
                        "sufficient_for_scope_review",
                        "needs_clarification",
                    }
                    or employment_information
                    or employment_condition
                )
            )
        elif opportunity_type == "contract":
            sufficiently_understood = bool(
                (tasks or deliverables)
                and (
                    output_formats
                    or acceptance_criteria
                    or workload
                    or client_instructions
                    or corroborating_signals
                )
            )
        elif opportunity_type == "gig_microtask":
            sufficiently_understood = bool(
                tasks or workload
            )
        elif opportunity_type == "bounty":
            sufficiently_understood = bool(
                tasks or deliverables or acceptance_criteria
            )
        elif opportunity_type == "competition":
            sufficiently_understood = bool(
                tasks or deliverables or acceptance_criteria
            )
        elif opportunity_type == "other_legitimate_work":
            sufficiently_understood = bool(
                has_primary_signal
                and (
                    tasks
                    or deliverables
                    or client_instructions
                    or employment_evidence
                    or has_observed_requirement
                )
            )
        else:
            sufficiently_understood = bool(
                tasks or deliverables
            )

        if sufficiently_understood:
            signals.append("sufficient_understanding")

        # Current availability comes from the existing temporal evidence
        # owner. Unknown is deliberately not treated as current.
        temporal = (
            temporal_availability
            if isinstance(temporal_availability, dict)
            else {}
        )
        current_availability = str(
            temporal.get("current_availability") or "unknown"
        )
        freshness_status = str(
            temporal.get("freshness_status") or "unknown"
        )

        current = current_availability == "likely_available"
        if current:
            signals.append("current_availability")

        # Actionability comes from the existing application classifier.
        application = (
            application_mode
            if isinstance(application_mode, dict)
            else {}
        )
        application_path = str(
            application.get("mode") or "unknown"
        )
        actionable = application_path in {
            "application",
            "direct_or_no_application",
        }

        if actionable:
            signals.append("actionable_application_path")

        # Unknowns remain useful evidence, but only unknowns that prevent
        # understanding the actual opportunity should block qualification.
        blocking_unknowns = []
        for unknown in unknowns:
            normalized = str(unknown).lower()
            if (
                "specific tasks" in normalized
                and not tasks
                and not employment_evidence
            ):
                blocking_unknowns.append(unknown)

        sufficiently_understood = (
            sufficiently_understood
            and not blocking_unknowns
        )

        qualified = bool(
            has_primary_signal
            and sufficiently_understood
            and current
            and actionable
        )

        blocking_reasons = []
        if not has_primary_signal:
            blocking_reasons.append("insufficient_primary_work_evidence")
        if not sufficiently_understood:
            blocking_reasons.append("insufficient_understanding")
        if not current:
            blocking_reasons.append("current_availability_not_established")
        if not actionable:
            blocking_reasons.append("no_actionable_application_path")

        if blocking_unknowns:
            blocking_reasons.append("blocking_unknown_requirements")

        if not has_primary_signal:
            qualification_reason = (
                "Insufficient corroborating evidence for an actionable "
                "work opportunity."
            )
        elif qualified:
            qualification_reason = (
                "Evidence supports a real, sufficiently understood, "
                "current, and actionable work opportunity."
            )
        else:
            qualification_reason = (
                "Qualification requires real work evidence, sufficient "
                "understanding, current availability, and an actionable "
                "application path."
            )

        return {
            "qualified": qualified,
            "opportunity_type": opportunity_type,
            "certificate_requirement": certificate_requirement,
            "reason": qualification_reason,
            "work_evidence": {
                "observed": has_primary_signal,
            },
            "signals": signals,
            "corroborating_signals": corroborating_signals,
            "blocking_reasons": blocking_reasons,
            "understanding": {
                "sufficient": sufficiently_understood,
                "investigation_status": investigation_status,
                "unknown_count": len(unknowns),
                "blocking_unknowns": blocking_unknowns,
            },
            "current": {
                "established": current,
                "current_availability": current_availability,
                "freshness_status": freshness_status,
                "basis": temporal.get("availability_basis"),
            },
            "actionability": {
                "actionable": actionable,
                "application_mode": application_path,
            },
        }

    def discover_url(
        self,
        url,
        lane=None,
        title=None,
        source_name="public_web",
        source_type="web",
        provider_description=None,
        category=None,
        skills=None,
        estimated_amount=0,
        currency="ZAR",
        metadata=None,
    ):
        """
        Collect one explicit public URL and turn it into a WorkHunter
        candidate.

        The URL must be supplied by the caller. This method does not
        perform search-engine discovery.
        """
        url = self._text(url)
        if not url:
            raise ValueError("URL is required.")

        title = self._text(title)
        if not title:
            raise ValueError("title is required.")

        lane = self._text(lane).lower() if lane is not None else None
        if lane is not None and lane not in self.work_hunter.VALID_LANES:
            raise ValueError(
                "lane must be commerce, coding, or xyfuss_capability"
            )

        observation = self.collector.collect_url(
            url=url,
            source_name=source_name,
            source_type=source_type,
        )

        direct_content_available = bool(
            observation.get("content_available")
        )

        if direct_content_available:
            extracted = self.collector.extract_text(
                observation,
                observation.get("content", b""),
            )

            cleaned = self.collector.clean_extracted_text(extracted)

            text = cleaned.get("text", "")

            structured_data = self.collector.extract_json_ld(
                observation,
                observation.get("content", b""),
            )
            link_observations = self.collector.extract_links(
                observation,
                observation.get("content", b""),
            )
        else:
            text = ""
            structured_data = {}
            link_observations = {"links": []}

            provider_description = self._text(provider_description)

            if not provider_description:
                result = {
                    "status": "collection_failed",
                    "url": url,
                    "observation": observation,
                    "created_at": datetime.now().isoformat(),
                }
                self.discoveries.append(result)
                self.last_discovery = result
                return result

        structured_job_text = self._structured_job_text(structured_data)
        structured_job_description = self._structured_job_description(
            structured_data
        )

        compensation = self._structured_compensation(structured_data)
        if compensation["status"] == "unknown":
            compensation = self._page_text_compensation(text)

        source_classification = self.source_classifier.classify(
            url=url,
            title=title,
            text=text,
            structured_data=structured_data,
            observation=observation,
        )

        provider_description = self._text(provider_description)

        description_provenance = "unknown"
        if isinstance(metadata, dict):
            description_provenance = self._text(
                metadata.get("description_provenance"),
                "unknown",
            )

        trusted_provider_description = (
            provider_description
            if description_provenance == "provider_opportunity"
            else ""
        )

        if trusted_provider_description:
            analysis_text = (
                f"{trusted_provider_description[:5000]}\n\n"
                f"{text[:3000]}"
            )[:9000]
        elif structured_job_text:
            analysis_text = f"{structured_job_text}\n\n{text[:3000]}"[:9000]
        else:
            analysis_text = text[:3000]

        requirement_input = self._build_requirement_input(
            provider_description=provider_description,
            description_provenance=description_provenance,
            structured_job_description=structured_job_description,
            structured_job_text=structured_job_text,
            page_text=text,
        )

        classification_input = {
            "title": title,
            "description": analysis_text,
            "category": category,
            "skills": skills if isinstance(skills, list) else [],
        }

        observed_classification = self.lane_classifier.classify(
            classification_input
        )

        if lane is None:
            lane_classification = observed_classification
            lane = lane_classification["lane"]
        else:
            lane_classification = {
                "lane": lane,
                "confidence": "provider_supplied",
                "evidence": ["Explicit lane supplied by caller."],
                "scores": {},
            }

        application_mode = self.classify_application_mode(
            analysis_text,
            links=link_observations.get("links", []),
        )
        availability = self.classify_availability(text)
        temporal_availability = self.assess_temporal_availability(
            text,
            structured_data=structured_data,
            collected_at=observation.get("collected_at"),
        )

        observation_fingerprint = self._observation_fingerprint(
            url,
            text[:3000],
        )

        if (
            self.evidence_engine is not None
            and not self._has_existing_observation(
                observation_fingerprint
            )
        ):
            self.evidence_engine.create_record(
                source=source_name,
                observation=(
                    f"Public opportunity page collected: {title}"
                ),
                classification="observation",
                confidence="LOW",
                supporting_evidence={
                    "url": url,
                    "source_type": source_type,
                    "retrieval": observation.get(
                        "retrieval",
                        {},
                    ),
                    "extracted_text": text[:3000],
                    "observation_fingerprint": observation_fingerprint,
                },
                verification="unverified",
            )

        evidence = [
            {
                "type": "public_source",
                "source": source_name,
                "url": url,
                "description": (
                    "Public page collected by GlobalCollector."
                    if direct_content_available
                    else "Provider-supplied opportunity evidence from "
                    f"{source_name}.",
                ),
            }
        ]

        metadata_dict = (
            metadata
            if isinstance(metadata, dict)
            else {}
        )
        index_expansion_depth = int(
            metadata_dict.get("index_expansion_depth", 0) or 0
        )

        if (
            source_classification["page_type"] == "opportunity_index"
            and index_expansion_depth == 0
        ):
            child_urls = self._extract_opportunity_links(
                observation,
                url,
            )

            child_results = []
            child_lane = (
                lane
                if lane in self.work_hunter.VALID_LANES
                else None
            )

            for child_url in child_urls:
                child_result = self.discover_url(
                    url=child_url,
                    lane=child_lane,
                    title=child_url,
                    source_name=source_name,
                    source_type=source_type,
                    category=category,
                    skills=skills,
                    metadata={
                        "index_expansion_depth": 1,
                        "discovery_parent_url": url,
                        "discovery_source_page_type": (
                            source_classification["page_type"]
                        ),
                        "discovery_relation": "index_child",
                    },
                )
                child_results.append(child_result)

            result = {
                "status": "index_expanded",
                "source_classification": source_classification,
                "child_urls": child_urls,
                "child_results": child_results,
                "observation": {
                    "retrieval": observation.get("retrieval", {}),
                    "source": observation.get("source", {}),
                },
                "application_mode": application_mode,
                "availability": availability,
                "created_at": datetime.now().isoformat(),
            }
            self.discoveries.append(result)
            self.last_discovery = result
            return result

        if source_classification["page_type"] == "retrieval_failed":
            result = {
                "status": "retrieval_failed",
                "url": url,
                "title": title,
                "source_classification": source_classification,
                "observation": {
                    "retrieval": observation.get("retrieval", {}),
                    "source": observation.get("source", {}),
                },
                "application_mode": application_mode,
                "availability": availability,
                "candidate_created": False,
                "created_at": datetime.now().isoformat(),
            }
            self.discoveries.append(result)
            self.last_discovery = result
            return result

        if source_classification["page_type"] in {
            "opportunity_index",
            "company_careers",
            "discussion_information",
            "search_result",
            "invalid_content",
        }:
            result = {
                "status": "source_not_actionable",
                "source_classification": source_classification,
                "observation": {
                    "retrieval": observation.get("retrieval", {}),
                    "source": observation.get("source", {}),
                },
                "application_mode": application_mode,
                "availability": availability,
                "created_at": datetime.now().isoformat(),
            }
            self.discoveries.append(result)
            self.last_discovery = result
            return result

        structured_skills = (
            self._canonical_skills_from_structured_data(
                structured_data
            )
        )

        classification_skills = (
            self._canonical_skills_from_classification(
                observed_classification
            )
        )


        requirement_specification = self.requirement_investigator.investigate(
            request=requirement_input[:5000],
            source=source_name,
            url=url,
            metadata={
                "request_type": "public_job_page",
                "title": title,
                "lane": lane,
                "category": category or lane,
            },
        )

        opportunity_type_classification = (
            self.opportunity_type_classifier.classify(
                {
                    "title": title,
                    "description": text,
                    "category": category or lane,
                    "content": analysis_text,
                    "skills": (
                        skills
                        if isinstance(skills, list)
                        else []
                    ),
                    "metadata": {
                        "provider_description": provider_description,
                        "requirement_specification": (
                            requirement_specification
                        ),
                    },
                }
            )
        )

        requirement_skills = (
            self._canonical_skills_from_requirements(
                requirement_specification
            )
        )

        explicit_skills = (
            skills
            if isinstance(skills, list) and skills
            else []
        )

        if explicit_skills:
            base_skills = explicit_skills
        elif structured_skills:
            base_skills = structured_skills
        else:
            base_skills = classification_skills

        normalized_skills = sorted(
            {
                str(skill).strip().lower()
                for skill in (
                    base_skills
                    + requirement_skills
                )
                if str(skill).strip()
            }
        )

        qualification = self.qualify_work_opportunity(
            requirement_specification,
            opportunity_type_classification,
            temporal_availability=temporal_availability,
            application_mode=application_mode,
        )

        geographic_eligibility = self._assess_geographic_eligibility(
            structured_data,
            description="\n".join(
                part
                for part in (structured_job_description, text)
                if isinstance(part, str) and part.strip()
            )[:9000],
        )
        if geographic_eligibility == "unknown" and isinstance(metadata, dict):
            existing_geography = metadata.get("geographic_eligibility")
            if existing_geography in ("eligible", "ineligible", "unknown"):
                geographic_eligibility = existing_geography

        candidate = {
            "lane": lane,
            "title": title,
            "source": source_name,
            "description": (text or provider_description)[:3000],
            "url": url,
            "estimated_amount": estimated_amount,
            "currency": currency,
            "category": category or lane,
            "skills": normalized_skills,
            "evidence": evidence,
            "metadata": {
                **(
                    metadata
                    if isinstance(metadata, dict)
                    else {}
                ),
                "geographic_eligibility": geographic_eligibility,
                "compensation": compensation,
            "lane_classification": lane_classification,
            "source_classification": source_classification,
            "opportunity_type_classification": (
                opportunity_type_classification
            ),
            "requirement_specification": requirement_specification,
            "qualification": qualification,
                "application_mode": application_mode["mode"],
                "application_indicator": application_mode[
                    "application_indicator"
                ],
                "direct_indicator": application_mode[
                    "direct_indicator"
                ],
                "application_link_observed": application_mode[
                    "application_link_observed"
                ],
                "application_link_evidence": application_mode[
                    "application_link_evidence"
                ],
                "availability_status": availability["status"],
                "availability_open_indicator": availability[
                    "open_indicator"
                ],
                "availability_closed_indicator": availability[
                    "closed_indicator"
                ],
                "availability_expired_indicator": availability[
                    "expired_indicator"
                ],
                "current_availability": temporal_availability[
                    "current_availability"
                ],
                "freshness_status": temporal_availability[
                    "freshness_status"
                ],
                "freshness_age_days": temporal_availability[
                    "age_days"
                ],
                "freshness_basis": temporal_availability[
                    "freshness_basis"
                ],
                "availability_basis": temporal_availability[
                    "availability_basis"
                ],
                "date_posted": temporal_availability[
                    "date_posted"
                ],
                "date_modified": temporal_availability[
                    "date_modified"
                ],
                "valid_through": temporal_availability[
                    "valid_through"
                ],
                "closing_date": temporal_availability[
                    "closing_date"
                ],
                "temporal_evidence": temporal_availability[
                    "temporal_evidence"
                ],
                "discovered_at": datetime.now().isoformat(),
            },
        }

        work_evidence = qualification.get("work_evidence", {})
        if not work_evidence.get("observed", False):
            result = {
                "status": "not_work_opportunity",
                "candidate": candidate,
                "qualification": qualification,
                "observation": {
                    "retrieval": observation.get("retrieval", {}),
                    "source": observation.get("source", {}),
                },
                "application_mode": application_mode,
                "availability": availability,
                "created_at": datetime.now().isoformat(),
            }
            self.discoveries.append(result)
            self.last_discovery = result
            return result

        if lane == "unknown":
            result = {
                "status": "lane_unclassified",
                "candidate": candidate,
                "qualification": qualification,
                "observation": {
                    "retrieval": observation.get("retrieval", {}),
                    "source": observation.get("source", {}),
                },
                "application_mode": application_mode,
                "availability": availability,
                "created_at": datetime.now().isoformat(),
            }
            self.discoveries.append(result)
            self.last_discovery = result
            return result

        work_candidate = self.work_hunter.hunt_candidate(candidate)

        result = {
            "status": "candidate_created",
            "candidate": work_candidate,
            "observation": {
                "retrieval": observation.get("retrieval", {}),
                "source": observation.get("source", {}),
            },
            "application_mode": application_mode,
            "availability": availability,
            "created_at": datetime.now().isoformat(),
        }

        self.discoveries.append(result)
        self.last_discovery = result

        return result

    def status(self):
        return {
            "version": self.VERSION,
            "discoveries": len(self.discoveries),
            "has_last_discovery": self.last_discovery is not None,
        }
