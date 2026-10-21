import re


class WorkOpportunitySourceClassifier:
    """
    Classify the kind of public source/page being analyzed.

    This component only classifies observed source evidence. It does not
    search, collect, qualify, accept, contact, execute, or create work.
    """

    VERSION = 1

    INDIVIDUAL_OPPORTUNITY = "individual_opportunity"
    OPPORTUNITY_INDEX = "opportunity_index"
    COMPANY_CAREERS = "company_careers"
    DISCUSSION_INFORMATION = "discussion_information"
    SEARCH_RESULT = "search_result"
    INVALID_CONTENT = "invalid_content"
    RETRIEVAL_FAILED = "retrieval_failed"
    UNKNOWN = "unknown"

    def classify(
        self,
        *,
        url="",
        title="",
        text="",
        structured_data=None,
        observation=None,
    ):
        url = str(url or "").strip()
        title = str(title or "").strip()
        text = str(text or "").strip()

        observation = (
            observation if isinstance(observation, dict) else {}
        )
        retrieval = observation.get("retrieval", {})
        if not isinstance(retrieval, dict):
            retrieval = {}

        content_type = str(
            retrieval.get("content_type", "")
        ).lower()
        status = str(
            retrieval.get("status", "")
        ).upper()

        if status not in {"", "SUCCESS"}:
            return self._result(
                self.RETRIEVAL_FAILED,
                "low",
                [f"Source retrieval failed with status: {status}."],
            )

        if self._looks_binary(text):
            return self._result(
                self.INVALID_CONTENT,
                "high",
                ["Observed content contains binary or non-text data."],
            )

        if content_type and not any(
            value in content_type
            for value in (
                "text/html",
                "application/xhtml",
                "text/plain",
            )
        ):
            return self._result(
                self.INVALID_CONTENT,
                "medium",
                [f"Unsupported content type: {content_type}"],
            )

        combined = f"{title}\n{text}".lower()

        unavailable_patterns = (
            r"\bsorry,?\s+this\s+(?:product|item)\s+is\s+unavailable\b",
            r"\bthis\s+(?:product|item)\s+is\s+unavailable\b",
        )
        if any(
            re.search(pattern, combined)
            for pattern in unavailable_patterns
        ):
            return self._result(
                self.INVALID_CONTENT,
                "high",
                ["Page explicitly reports that its product or item is unavailable."],
            )

        if self._looks_like_index(combined, url):
            return self._result(
                self.OPPORTUNITY_INDEX,
                "medium",
                ["Page contains evidence of multiple opportunities or listings."],
            )

        if self._looks_like_company_careers(combined, url):
            return self._result(
                self.COMPANY_CAREERS,
                "medium",
                ["Page contains company career or vacancy navigation evidence."],
            )

        if self._looks_like_discussion(combined, url):
            return self._result(
                self.DISCUSSION_INFORMATION,
                "medium",
                ["Page contains discussion or informational-community evidence."],
            )

        if self._looks_like_search_result(combined, url):
            return self._result(
                self.SEARCH_RESULT,
                "medium",
                ["Page appears to represent search-result evidence."],
            )

        if self._has_job_posting(structured_data):
            return self._result(
                self.INDIVIDUAL_OPPORTUNITY,
                "high",
                ["Structured JobPosting evidence is present."],
            )

        if self._looks_like_individual_opportunity(combined):
            return self._result(
                self.INDIVIDUAL_OPPORTUNITY,
                "medium",
                ["Page contains evidence consistent with an individual work opportunity."],
            )

        return self._result(
            self.UNKNOWN,
            "low",
            ["Insufficient evidence to classify the source safely."],
        )

    @staticmethod
    def _result(page_type, confidence, evidence):
        return {
            "page_type": page_type,
            "confidence": confidence,
            "evidence": list(evidence),
        }

    @staticmethod
    def _has_job_posting(structured_data):
        if not isinstance(structured_data, dict):
            return False

        records = structured_data.get("records", [])
        if not isinstance(records, list):
            return False

        for record in records:
            if not isinstance(record, dict):
                continue

            record_type = record.get("@type", record.get("type", ""))

            if isinstance(record_type, list):
                values = record_type
            else:
                values = [record_type]

            for value in values:
                if str(value).strip().lower() == "jobposting":
                    return True

        return False

    @staticmethod
    def _looks_binary(text):
        if not text:
            return False

        replacement_count = text.count("\ufffd")
        control_count = sum(
            1
            for char in text
            if ord(char) < 32 and char not in "\n\r\t"
        )

        return (
            replacement_count >= 5
            or control_count >= 5
        )

    @staticmethod
    def _looks_like_index(text, url):
        index_patterns = (
            r"\bjobs?\s+board\b",
            r"\bjob\s+board\b",
            r"\bjobs?\s+list\b",
            r"\bjobs?\s+listing\b",
            r"\bremote\s+jobs?\b",
            r"\bfreelance\s+jobs?\b",
            r"\bjob\s+search\b",
            r"\bsearch\s+jobs?\b",
            r"\b\d[\d,]*\s+(?:open\s+)?jobs?\b",
            r"\bmultiple\s+(?:jobs?|opportunities)\b",
        )

        url_patterns = (
            r"/jobs/?$",
            r"/job-board",
            r"/search",
            r"/job-search(?:/|$)",
            r"/freelance-jobs",
        )

        return (
            any(re.search(pattern, text) for pattern in index_patterns)
            or any(re.search(pattern, url.lower()) for pattern in url_patterns)
        )

    @staticmethod
    def _looks_like_company_careers(text, url):
        patterns = (
            r"\bcareers?\b",
            r"\bcareer opportunities\b",
            r"\bjoin our team\b",
            r"\bvacancies\b",
            r"\bwork with us\b",
        )

        return any(re.search(pattern, text) for pattern in patterns) and (
            "career" in url.lower()
            or "jobs" in url.lower()
            or "vacanc" in url.lower()
            or "careers" in text
        )

    @staticmethod
    def _looks_like_discussion(text, url):
        patterns = (
            r"\bdiscussion\b",
            r"\bforum\b",
            r"\bcomments?\b",
            r"\bcommunity\b",
            r"\bwhat do you think\b",
            r"\bdoes anyone\b",
            r"\bthose who\b",
        )

        return (
            "reddit.com" in url.lower()
            or any(re.search(pattern, text) for pattern in patterns)
        )

    @staticmethod
    def _looks_like_search_result(text, url):
        return (
            "search results" in text
            or "search result" in text
            or "/search" in url.lower()
        )

    @staticmethod
    def _looks_like_individual_opportunity(text):
        patterns = (
            r"\bapply now\b",
            r"\bhow to apply\b",
            r"\bapplication deadline\b",
            r"\bresponsibilities\b",
            r"\brequirements\b",
            r"\bqualifications\b",
            r"\bjob description\b",
            r"\bposition\b",
            r"\brole\b",
            r"\bcontract\b",
            r"\bneed(?:s)?\s+(?:a\s+)?freelancer\b",
            r"\bfreelanc(?:e|er)\b",
        )

        service_patterns = (
            r"\bwe offer\b.{0,80}\bservices?\b",
        )
        recruitment_patterns = (
            r"\bapply now\b",
            r"\bhow to apply\b",
            r"\bapplication deadline\b",
            r"\bneed(?:s)?\s+(?:a\s+)?freelancer\b",
            r"\blooking for (?:a )?freelancer\b",
            r"\bwe are hiring\b",
            r"\bjob description\b",
        )

        advertises_services = any(
            re.search(pattern, text) for pattern in service_patterns
        )
        shows_recruitment = any(
            re.search(pattern, text) for pattern in recruitment_patterns
        )
        if advertises_services and not shows_recruitment:
            return False

        matches = sum(
            1
            for pattern in patterns
            if re.search(pattern, text)
        )

        return matches >= 2
