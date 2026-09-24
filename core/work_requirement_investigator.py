import re
from datetime import datetime


class WorkRequirementInvestigator:
    """
    Convert an explicit customer/job request into a structured requirement
    specification.

    This component investigates what the customer explicitly requested,
    records evidence, identifies uncertainty, and avoids inventing missing
    requirements.

    It does not accept work, approve commitments, execute work, contact
    customers, or declare delivery verified.
    """

    VERSION = "1.0"

    _TASK_PATTERNS = (
        r"\b(?:needs?|need|requires?|require|looking for|wants?|want)\s+"
        r"(?P<task>[^.;]+)",
        r"^\s*(?!A\s+client\b|The\s+client\b|Client\b)"
        r"(?P<task>[^.;]+?)(?=\.|\bdeliver\b|\bsubmit\b)",
    )

    _DELIVERABLE_PATTERNS = (
        r"\bdeliver(?:able|ables)?\s*[:\-]\s*(?P<value>[^.;]+)",
        r"\bdeliver\s+(?P<value>[^.;]+?)(?=\s+\bby\b|\s+\bdeadline\b|[.;]|$)",
        r"\bsubmit\s+(?P<value>[^.;]+)",
        r"\bprovide\s+(?P<value>[^.;]+)",
        r"\breturn\s+(?P<value>[^.;]+)",
        r"\bsend\s+(?P<value>[^.;]+)",
    )

    _FORMAT_PATTERNS = (
        r"\b(?:format|file format|output format)\s*[:\-]\s*"
        r"(?P<value>[^.;]+)",
        r"\bin\s+(?P<value>CSV|JSON|Excel|XLSX|PDF|DOCX|TXT)\b",
    )

    _DEADLINE_PATTERNS = (
        r"\bdeadline\s*[:\-]\s*(?P<value>[^.;]+)",
        r"\bdue\s+(?P<value>[^.;]+)",
        r"\bby\s+(?P<value>\d{4}[-/]\d{1,2}[-/]\d{1,2})\b",
        r"\bby\s+(?P<value>\d{1,2}\s+"
        r"(?:January|February|March|April|May|June|July|August|"
        r"September|October|November|December)\s+\d{4})\b",
    )

    _ACCEPTANCE_PATTERNS = (
        r"\bacceptance\s+criteria\s*[:\-]\s*(?P<value>[^.;]+)",
        r"\baccepted\s+when\s*[:\-]\s*(?P<value>[^.;]+)",
    )

    _PAYMENT_PATTERNS = (
        r"\b(?P<currency>ZAR|USD|EUR|GBP)\s*"
        r"(?P<amount>\d+(?:[.,]\d{1,2})?)\b",
        r"\b(?P<amount>\d+(?:[.,]\d{1,2})?)\s*"
        r"(?P<currency>ZAR|USD|EUR|GBP)\b",
        r"\bpayment\s*[:\-]\s*(?P<value>[^.;]+)",
    )

    @staticmethod
    def _text(value):
        return str(value or "").strip()

    @staticmethod
    def _unique(values):
        result = []
        seen = set()

        for value in values:
            normalized = str(value).strip()
            key = normalized.lower()

            if normalized and key not in seen:
                seen.add(key)
                result.append(normalized)

        return result

    @classmethod
    def _extract_pattern_values(cls, text, patterns):
        values = []

        for pattern in patterns:
            for match in re.finditer(
                pattern,
                text,
                flags=re.IGNORECASE,
            ):
                groups = match.groupdict()
                value = groups.get("value") or groups.get("task")
                if value:
                    values.append(value.strip())

        return cls._unique(values)

    @classmethod
    def _extract_tasks(cls, text):
        tasks = cls._extract_pattern_values(
            text,
            cls._TASK_PATTERNS,
        )

        # Keep this conservative. A sentence such as
        # "A client needs data cleaning and validation services"
        # is useful evidence, but we should not pretend every noun phrase
        # in a page is a separate customer requirement.
        filtered_tasks = [
            task
            for task in tasks
            if not task.strip().lower().endswith("before delivery")
        ]
        return cls._unique(filtered_tasks)

    @classmethod
    def _extract_deliverables(cls, text):
        return cls._extract_pattern_values(
            text,
            cls._DELIVERABLE_PATTERNS,
        )

    @classmethod
    def _extract_formats(cls, text):
        return cls._extract_pattern_values(
            text,
            cls._FORMAT_PATTERNS,
        )

    @classmethod
    def _extract_deadlines(cls, text):
        return cls._extract_pattern_values(
            text,
            cls._DEADLINE_PATTERNS,
        )

    @classmethod
    def _extract_acceptance_criteria(cls, text):
        return cls._extract_pattern_values(
            text,
            cls._ACCEPTANCE_PATTERNS,
        )

    @classmethod
    def _extract_payment(cls, text):
        for pattern in cls._PAYMENT_PATTERNS:
            match = re.search(
                pattern,
                text,
                flags=re.IGNORECASE,
            )

            if not match:
                continue

            groups = match.groupdict()

            amount = groups.get("amount")
            currency = groups.get("currency")

            if amount and currency:
                try:
                    numeric_amount = float(
                        amount.replace(",", ".")
                    )
                except ValueError:
                    numeric_amount = None

                if numeric_amount is not None:
                    return {
                        "amount": numeric_amount,
                        "currency": currency.upper(),
                        "evidence": match.group(0).strip(),
                    }

            value = groups.get("value")
            if value:
                return {
                    "statement": value.strip(),
                    "evidence": match.group(0).strip(),
                }

        return {}

    @classmethod
    def investigate(
        cls,
        request,
        source=None,
        url=None,
        metadata=None,
    ):
        """
        Investigate one explicit customer/job request.

        The returned specification distinguishes observed information from
        unknown information. Missing details are never silently invented.
        """
        original_request = cls._text(request)

        if not original_request:
            raise ValueError("request is required.")

        source = cls._text(source)
        url = cls._text(url)

        tasks = cls._extract_tasks(original_request)
        deliverables = cls._extract_deliverables(original_request)
        output_formats = cls._extract_formats(original_request)
        deadlines = cls._extract_deadlines(original_request)
        acceptance_criteria = cls._extract_acceptance_criteria(
            original_request
        )
        payment = cls._extract_payment(original_request)

        evidence = [
            {
                "type": "customer_request",
                "source": source or "customer_request",
                "url": url or None,
                "text": original_request[:5000],
            }
        ]

        unknowns = []

        if not tasks:
            unknowns.append("Specific tasks to be performed are unclear.")

        if not deliverables:
            unknowns.append(
                "Required deliverables are not explicitly specified."
            )

        if not output_formats:
            unknowns.append(
                "Required output format is not explicitly specified."
            )

        if not deadlines:
            unknowns.append(
                "Deadline is not explicitly specified."
            )

        if not acceptance_criteria:
            unknowns.append(
                "Client acceptance criteria are not explicitly specified."
            )

        if not payment:
            unknowns.append(
                "Payment terms are not explicitly specified."
            )

        if unknowns:
            investigation_status = "needs_clarification"
            confidence = "partial"
        else:
            investigation_status = "sufficient_for_scope_review"
            confidence = "high"

        specification = {
            "contract_version": cls.VERSION,
            "investigation_status": investigation_status,
            "confidence": confidence,
            "original_request": original_request,
            "requested_tasks": tasks,
            "required_inputs": [],
            "required_deliverables": deliverables,
            "output_format": output_formats,
            "constraints": [],
            "client_instructions": [],
            "acceptance_criteria": acceptance_criteria,
            "deadline": deadlines[0] if deadlines else None,
            "payment_terms": payment,
            "unknowns": unknowns,
            "client_questions": list(unknowns),
            "evidence": evidence,
            "metadata": (
                metadata
                if isinstance(metadata, dict)
                else {}
            ),
            "investigated_at": datetime.now().isoformat(),
        }

        return specification
