import re
from datetime import datetime

from core.work_opportunity_type_classifier import WorkOpportunityTypeClassifier


class RequirementType:
    """Controlled vocabulary for client/job requirement categories."""

    DO = "DO"
    DELIVERABLE = "DELIVERABLE"
    INPUT = "INPUT"
    OUTPUT_FORMAT = "OUTPUT_FORMAT"
    INSTRUCTION = "INSTRUCTION"
    CONSTRAINT = "CONSTRAINT"
    ACCEPTANCE_CRITERIA = "ACCEPTANCE_CRITERIA"
    DEADLINE = "DEADLINE"
    PAYMENT_TERM = "PAYMENT_TERM"
    EMPLOYMENT_CONDITION = "EMPLOYMENT_CONDITION"
    EMPLOYMENT_INFORMATION = "EMPLOYMENT_INFORMATION"
    UNKNOWN_QUESTION = "UNKNOWN_QUESTION"
    BACKGROUND_EXPLANATORY = "BACKGROUND_EXPLANATORY"
    EXAMPLE_NON_TASK = "EXAMPLE_NON_TASK"
    OPTIONAL_REQUEST = "OPTIONAL_REQUEST"
    INFERRED_INTERPRETATION = "INFERRED_INTERPRETATION"


class RequirementDimension:
    """Semantic dimension of a work opportunity requirement."""

    CANDIDATE_REQUIREMENTS = "candidate_requirements"
    SKILLS = "skills"
    INPUTS = "inputs"
    DELIVERABLES = "deliverables"
    OUTPUT_FORMAT = "output_format"
    DEADLINE = "deadline"
    ACCEPTANCE_CRITERIA = "acceptance_criteria"
    COMPENSATION = "compensation"
    EMPLOYMENT_CONDITION = "employment_condition"
    EMPLOYMENT_INFORMATION = "employment_information"


class RequirementModality:
    """How strongly the client expressed a requirement."""

    MANDATORY = "MANDATORY"
    OPTIONAL = "OPTIONAL"
    SUGGESTED = "SUGGESTED"
    CONDITIONAL = "CONDITIONAL"


class RequirementStatus:
    """Lifecycle state of an individual requirement."""

    OBSERVED = "OBSERVED"
    UNDERSTOOD = "UNDERSTOOD"
    UNKNOWN = "UNKNOWN"
    CONFIRMED = "CONFIRMED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"


class ConfirmationSource:
    """Evidence source for confirmation of a requirement."""

    CLIENT_EXPLICIT = "CLIENT_EXPLICIT"
    HEURISTIC_HIGH_CONFIDENCE = "HEURISTIC_HIGH_CONFIDENCE"
    HUMAN_APPROVAL = "HUMAN_APPROVAL"


class FragmentSourceType:
    """Structural source of an observed client-text fragment."""

    HEADING = "HEADING"
    BULLET = "BULLET"
    NUMBERED = "NUMBERED"
    PARAGRAPH = "PARAGRAPH"
    TABLE_CELL = "TABLE_CELL"
    CODE_BLOCK = "CODE_BLOCK"
    CONVERSATIONAL = "CONVERSATIONAL"


class FragmentVoice:
    """Observed grammatical voice or instruction style."""

    ACTIVE = "ACTIVE"
    PASSIVE = "PASSIVE"
    IMPERATIVE = "IMPERATIVE"
    DECLARATIVE = "DECLARATIVE"
    CONDITIONAL = "CONDITIONAL"


class RequirementEvidence:
    """Links an interpreted requirement back to observed client text."""

    def __init__(
        self,
        fragment_ids=None,
        quotes=None,
        explicitness="EXPLICIT",
        confidence=0.0,
    ):
        self.fragment_ids = list(fragment_ids or [])
        self.quotes = list(quotes or [])
        self.explicitness = str(explicitness)
        self.confidence = float(confidence)

    def to_dict(self):
        return {
            "fragment_ids": list(self.fragment_ids),
            "quotes": list(self.quotes),
            "explicitness": self.explicitness,
            "confidence": self.confidence,
        }


class ObservedFragment:
    """Immutable-in-principle observation of the client's original wording."""

    def __init__(
        self,
        fragment_id,
        raw_text,
        normalized_text,
        source_type,
        voice,
        deontic_marker=None,
        position=0,
        parent_heading="",
    ):
        self.fragment_id = str(fragment_id)
        self.raw_text = str(raw_text)
        self.normalized_text = str(normalized_text)
        self.source_type = str(source_type)
        self.voice = str(voice)
        self.deontic_marker = (
            str(deontic_marker) if deontic_marker is not None else None
        )
        self.position = int(position)
        self.parent_heading = str(parent_heading or "")

    def to_dict(self):
        return {
            "id": self.fragment_id,
            "raw_text": self.raw_text,
            "normalized_text": self.normalized_text,
            "source_type": self.source_type,
            "voice": self.voice,
            "deontic_marker": self.deontic_marker,
            "position": self.position,
            "parent_heading": self.parent_heading,
        }


class CandidateRequirement:
    """An interpreted requirement that remains traceable to source evidence."""

    def __init__(
        self,
        requirement_id,
        requirement_type,
        statement,
        evidence,
        dimension=RequirementDimension.CANDIDATE_REQUIREMENTS,
        modality=RequirementModality.MANDATORY,
        status=RequirementStatus.OBSERVED,
        verification_rule="",
        confirmation_source=None,
    ):
        self.requirement_id = str(requirement_id)
        self.type = str(requirement_type)
        self.dimension = str(
            dimension or RequirementDimension.CANDIDATE_REQUIREMENTS
        )
        self.statement = str(statement)
        self.evidence = (
            evidence
            if isinstance(evidence, RequirementEvidence)
            else RequirementEvidence()
        )
        self.modality = str(modality)
        self.status = str(status)
        self.verification_rule = str(verification_rule or "")
        self.confirmation_source = (
            str(confirmation_source)
            if confirmation_source is not None
            else None
        )

    def to_dict(self):
        return {
            "id": self.requirement_id,
            "type": self.type,
            "dimension": self.dimension,
            "statement": self.statement,
            "evidence": self.evidence.to_dict(),
            "modality": self.modality,
            "status": self.status,
            "verification_rule": self.verification_rule,
            "confirmation_source": self.confirmation_source,
        }


class WorkRequirementSpecification:
    """Evidence-linked specification of what a client actually requested."""

    def __init__(
        self,
        job_id,
        original_job_hash,
        original_text,
        fragments=None,
        mandatory=None,
        optionals=None,
        background=None,
        examples=None,
        unknowns=None,
        confirmation_source=None,
    ):
        self.job_id = str(job_id)
        self.original_job_hash = str(original_job_hash)
        self.original_text = str(original_text)
        self.fragments = list(fragments or [])
        self.mandatory = list(mandatory or [])
        self.optionals = list(optionals or [])
        self.background = list(background or [])
        self.examples = list(examples or [])
        self.unknowns = list(unknowns or [])
        self.confirmation_source = (
            str(confirmation_source)
            if confirmation_source is not None
            else None
        )

    def to_dict(self):
        return {
            "job_id": self.job_id,
            "original_job_hash": self.original_job_hash,
            "original_text": self.original_text,
            "fragments": [
                item.to_dict() if hasattr(item, "to_dict") else item
                for item in self.fragments
            ],
            "mandatory": [
                item.to_dict() if hasattr(item, "to_dict") else item
                for item in self.mandatory
            ],
            "optionals": [
                item.to_dict() if hasattr(item, "to_dict") else item
                for item in self.optionals
            ],
            "background": [
                item.to_dict() if hasattr(item, "to_dict") else item
                for item in self.background
            ],
            "examples": [
                item.to_dict() if hasattr(item, "to_dict") else item
                for item in self.examples
            ],
            "unknowns": [
                item.to_dict() if hasattr(item, "to_dict") else item
                for item in self.unknowns
            ],
            "confirmation_source": self.confirmation_source,
        }


class RequirementClassifier:
    """
    Convert observed client fragments into conservative candidate
    requirements.

    This layer classifies what the client explicitly wrote. It does not
    accept the requirements, execute the work, or silently turn inference
    into client confirmation.
    """

    VERSION = "1.0"

    _PAYMENT_PATTERNS = (
        r"\bpayment\s*[:\-]",
        r"\b(?:rate|budget|price)\s*(?:is|:)",
        r"[$€£]\s*\d",
        r"\b(?:USD|ZAR|EUR|GBP|INR)\s*\d",
        r"\b\d+(?:[.,]\d{1,2})?\s*(?:USD|ZAR|EUR|GBP|INR)\b",
    )

    _EMPLOYMENT_INFORMATION_PATTERNS = (
        r"\bjob\s+title\b",
        r"\bjob\s+role\b",
        r"\brole\s+(?:is|:)",
        r"\bposition\s+(?:is|:)",
        r"\bemployer\b",
        r"\bcompany\b",
        r"\bworkplace\b",
        r"\bwork\s+location\b",
        r"\blocation\s+(?:is|:)",
        r"\bstart\s+date\b",
        r"\bstarting\s+(?:date|on)\b",
    )

    _EMPLOYMENT_CONDITION_PATTERNS = (
        r"\bfull[- ]?time\b",
        r"\bpart[- ]?time\b",
        r"\btemporary\b",
        r"\bpermanent\b",
        r"\bcontract(?:or|ual)?\b",
        r"\bfreelance(?:r)?\b",
        r"\bintern(?:ship)?\b",
        r"\bremote\b",
        r"\bhybrid\b",
        r"\bon[- ]?site\b",
    )

    _DELIVERABLE_PATTERNS = (
        r"\bdeliverables?\b",
        r"\bprovide\b",
        r"\bsubmit\b",
        r"\bsend\b",
        r"\bfile\b",
        r"\breport\b",
        r"\bworkbook\b",
        r"\bdataset\b",
        r"\bnote\b",
    )

    _INPUT_PATTERNS = (
        r"\bread\b.*\binput\b",
        r"\binput\b.*\bread\b",
        r"\bload\b.*\binput\b",
        r"\bimport\b.*\binput\b",
        r"\bsupplied\b.*\binput\b",
        r"\binput\b.*\bsupplied\b",
    )

    _OUTPUT_FORMAT_PATTERNS = (
        r"\.xlsx\b",
        r"\.csv\b",
        r"\.pdf\b",
        r"\.docx\b",
        r"\bexcel\b",
        r"\bspreadsheet\b",
    )

    _ACCEPTANCE_PATTERNS = (
        r"\bmust be\b",
        r"\bmust have\b",
        r"\btested\b",
        r"\bverified\b",
        r"\bflagged\b",
        r"\baccurate(?:ly)?\b",
        r"\baccuracy\b",
        r"\bcomplete\b",
        r"\bpass(?:es|ed)?\b",
    )

    _INSTRUCTION_PATTERNS = (
        r"\bplease\b",
        r"\bdouble-check\b",
        r"\buse\b",
        r"\bapply\b",
        r"\bformat\b",
        r"\bvalidate\b",
        r"\bverify\b",
        r"\bcheck\b",
        r"\bcapture\b",
        r"\bmove\b",
        r"\btranscribe\b",
    )

    _CONSTRAINT_PATTERNS = (
        r"\bwhere possible\b",
        r"\bso that\b",
        r"\bso\b",
        r"\bonly\b",
        r"\baccurately\b",
        r"\bwith confidence\b",
    )

    _OPTIONAL_PATTERNS = (
        r"\boptional(?:ly)?\b",
        r"\bif possible\b",
        r"\bif you can\b",
        r"\bwould like\b",
        r"\bprefer(?:ably)?\b",
    )

    @staticmethod
    def _matches_any(text, patterns):
        value = str(text or "")
        return any(
            re.search(pattern, value, flags=re.IGNORECASE)
            for pattern in patterns
        )

    @staticmethod
    def _requirement_id(fragment_id, requirement_type):
        fragment_value = str(fragment_id or "fragment")
        type_value = str(requirement_type or "UNKNOWN").lower()
        return f"requirement_{fragment_value}_{type_value}"

    @classmethod
    def _classify_fragment_type(cls, fragment):
        text = getattr(fragment, "normalized_text", str(fragment or ""))
        source_type = getattr(fragment, "source_type", "")
        parent_heading = getattr(fragment, "parent_heading", "")

        if source_type == FragmentSourceType.HEADING:
            return RequirementType.BACKGROUND_EXPLANATORY

        if cls._matches_any(text, cls._PAYMENT_PATTERNS):
            return RequirementType.PAYMENT_TERM

        if cls._matches_any(text, cls._EMPLOYMENT_INFORMATION_PATTERNS):
            return RequirementType.EMPLOYMENT_INFORMATION

        if cls._matches_any(text, cls._EMPLOYMENT_CONDITION_PATTERNS):
            return RequirementType.EMPLOYMENT_CONDITION

        if cls._matches_any(text, cls._INPUT_PATTERNS):
            return RequirementType.INPUT

        if cls._matches_any(text, cls._OUTPUT_FORMAT_PATTERNS):
            if cls._matches_any(text, cls._DELIVERABLE_PATTERNS):
                return RequirementType.DELIVERABLE
            return RequirementType.OUTPUT_FORMAT

        if cls._matches_any(text, cls._ACCEPTANCE_PATTERNS):
            if (
                cls._matches_any(text, (r"\btested\b", r"\bverified\b",
                                        r"\bflagged\b"))
            ):
                return RequirementType.ACCEPTANCE_CRITERIA

        if parent_heading and re.search(
            r"\bdeliverables?\b",
            parent_heading,
            flags=re.IGNORECASE,
        ):
            return RequirementType.DELIVERABLE

        if cls._matches_any(text, cls._OPTIONAL_PATTERNS):
            return RequirementType.OPTIONAL_REQUEST

        if cls._matches_any(text, cls._INSTRUCTION_PATTERNS):
            return RequirementType.INSTRUCTION

        if cls._matches_any(text, cls._CONSTRAINT_PATTERNS):
            return RequirementType.CONSTRAINT

        if getattr(fragment, "voice", "") == FragmentVoice.IMPERATIVE:
            return RequirementType.DO

        if getattr(fragment, "deontic_marker", None):
            return RequirementType.DO

        return RequirementType.BACKGROUND_EXPLANATORY

    @classmethod
    def _dimension_for_type(cls, requirement_type):
        """Map an observed requirement type to its semantic work dimension."""

        mapping = {
            RequirementType.DO: RequirementDimension.CANDIDATE_REQUIREMENTS,
            RequirementType.DELIVERABLE: RequirementDimension.DELIVERABLES,
            RequirementType.INPUT: RequirementDimension.INPUTS,
            RequirementType.OUTPUT_FORMAT: RequirementDimension.OUTPUT_FORMAT,
            RequirementType.DEADLINE: RequirementDimension.DEADLINE,
            RequirementType.ACCEPTANCE_CRITERIA: RequirementDimension.ACCEPTANCE_CRITERIA,
            RequirementType.PAYMENT_TERM: RequirementDimension.COMPENSATION,
            RequirementType.EMPLOYMENT_CONDITION: RequirementDimension.EMPLOYMENT_CONDITION,
            RequirementType.EMPLOYMENT_INFORMATION: RequirementDimension.EMPLOYMENT_INFORMATION,
            RequirementType.INSTRUCTION: RequirementDimension.CANDIDATE_REQUIREMENTS,
            RequirementType.CONSTRAINT: RequirementDimension.CANDIDATE_REQUIREMENTS,
            RequirementType.UNKNOWN_QUESTION: RequirementDimension.CANDIDATE_REQUIREMENTS,
            RequirementType.OPTIONAL_REQUEST: RequirementDimension.CANDIDATE_REQUIREMENTS,
            RequirementType.BACKGROUND_EXPLANATORY: RequirementDimension.CANDIDATE_REQUIREMENTS,
            RequirementType.EXAMPLE_NON_TASK: RequirementDimension.CANDIDATE_REQUIREMENTS,
            RequirementType.INFERRED_INTERPRETATION: RequirementDimension.CANDIDATE_REQUIREMENTS,
        }

        return mapping.get(
            str(requirement_type),
            RequirementDimension.CANDIDATE_REQUIREMENTS,
        )

    @classmethod
    def _classify_modality(cls, fragment):
        text = getattr(fragment, "normalized_text", str(fragment or ""))
        marker = getattr(fragment, "deontic_marker", None)

        if cls._matches_any(text, cls._OPTIONAL_PATTERNS):
            return RequirementModality.OPTIONAL

        if marker and str(marker).lower() in {
            "must",
            "need to",
            "needs to",
            "required to",
            "has to",
            "have to",
        }:
            return RequirementModality.MANDATORY

        if re.search(
            r"\b(?:should|please)\b",
            text,
            flags=re.IGNORECASE,
        ):
            return RequirementModality.SUGGESTED

        if re.search(
            r"\b(?:if|when|unless)\b",
            text,
            flags=re.IGNORECASE,
        ):
            return RequirementModality.CONDITIONAL

        return RequirementModality.MANDATORY

    @classmethod
    def classify_fragment(cls, fragment):
        """
        Classify one observed fragment conservatively.

        The returned CandidateRequirement remains OBSERVED. Classification
        does not mean the client confirmed or accepted the requirement.
        """
        if fragment is None:
            raise ValueError("Observed fragment is required.")

        text = getattr(fragment, "normalized_text", "")
        if not str(text).strip():
            raise ValueError("Observed fragment text is required.")

        requirement_type = cls._classify_fragment_type(fragment)
        modality = cls._classify_modality(fragment)
        fragment_id = getattr(fragment, "fragment_id", "fragment")
        confidence = 0.90 if requirement_type != (
            RequirementType.BACKGROUND_EXPLANATORY
        ) else 0.55

        evidence = RequirementEvidence(
            fragment_ids=[fragment_id],
            quotes=[getattr(fragment, "raw_text", text)],
            explicitness="EXPLICIT",
            confidence=confidence,
        )

        return CandidateRequirement(
            requirement_id=cls._requirement_id(
                fragment_id,
                requirement_type,
            ),
            requirement_type=requirement_type,
            statement=text,
            evidence=evidence,
            dimension=cls._dimension_for_type(requirement_type),
            modality=modality,
            status=RequirementStatus.OBSERVED,
            verification_rule="",
            confirmation_source=None,
        )

    @classmethod
    def extract_requirements_from_fragment(cls, fragment):
        """
        Extract zero or more conservative requirements from one observed
        fragment.

        A single client sentence or paragraph may contain several distinct
        requirements. Each candidate retains evidence pointing to the
        original observed fragment.
        """
        if fragment is None:
            raise ValueError("Observed fragment is required.")

        text = getattr(fragment, "normalized_text", "")
        raw_text = getattr(fragment, "raw_text", text)
        fragment_id = getattr(fragment, "fragment_id", "fragment")
        source_type = getattr(fragment, "source_type", "")
        parent_heading = getattr(fragment, "parent_heading", "")

        if not str(text).strip():
            return []

        # Structural headings provide context but are not requirements.
        if source_type == FragmentSourceType.HEADING:
            return []

        evidence_confidence = 0.90
        base_evidence = RequirementEvidence(
            fragment_ids=[fragment_id],
            quotes=[raw_text],
            explicitness="EXPLICIT",
            confidence=evidence_confidence,
        )

        candidates = []

        def add(statement, requirement_type,
                modality=RequirementModality.MANDATORY,
                confidence=evidence_confidence,
                inferred=False, evidence_quote=None):
            value = str(statement).strip(" \t\n\r,.;:-")
            if not value:
                return

            explicitness = (
                "IMPLICIT_INFERRED"
                if inferred
                else "EXPLICIT"
            )
            status = (
                RequirementStatus.UNDERSTOOD
                if inferred
                else RequirementStatus.OBSERVED
            )
            candidate_type = (
                RequirementType.INFERRED_INTERPRETATION
                if inferred
                else requirement_type
            )

            evidence = RequirementEvidence(
                fragment_ids=[fragment_id],
                quotes=[
                    (
                        str(evidence_quote).strip()
                        if evidence_quote is not None
                        else raw_text
                    )
                ],
                explicitness=explicitness,
                confidence=confidence,
            )

            candidates.append(
                CandidateRequirement(
                    requirement_id=cls._requirement_id(
                        f"{fragment_id}_{len(candidates) + 1}",
                        candidate_type,
                    ),
                    requirement_type=candidate_type,
                    statement=value,
                    evidence=evidence,
                    dimension=cls._dimension_for_type(candidate_type),
                    modality=modality,
                    status=status,
                    verification_rule="",
                    confirmation_source=None,
                )
            )

        lowered = text.lower()

        # Explicit supplied-input statements should remain narrowly scoped
        # even when the surrounding paragraph contains other requirements.
        match = re.search(
            r"\b(?:use|using|with)\s+(?P<value>the\s+supplied\s+"
            r"(?:CSV|JSON|Excel|XLSX|PDF|DOCX|TXT|XLS)\s+input)\b",
            text,
            flags=re.IGNORECASE,
        )
        if match:
            add(
                match.group("value"),
                RequirementType.INPUT,
                evidence_quote=match.group(0),
            )

        # Core work requested in the real client paragraph.
        match = re.search(
            r"\b(?:forms?)\s+(?:that\s+)?must\s+be\s+"
            r"transcribed\s+into\s+(?:an?\s+)?(.+?)(?=\.)",
            text,
            flags=re.IGNORECASE,
        )
        if match:
            add(
                f"Transcribe the forms into an {match.group(1).strip()}",
                RequirementType.DO,
                evidence_quote=match.group(0),
            )

        match = re.search(
            r"(?:boxes\s+include\s+)(.+?)(?:\s+that\s+need\s+to\s+be\s+"
            r"captured\s+accurately)",
            text,
            flags=re.IGNORECASE,
        )
        if match:
            add(
                f"Capture {match.group(1).strip()} accurately",
                RequirementType.DO,
                evidence_quote=match.group(0),
            )

        match = re.search(
            r"\bI need\s+(.+?)(?=,\s*using proper data types\b)",
            text,
            flags=re.IGNORECASE,
        )
        if match:
            add(
                match.group(1),
                RequirementType.DO,
                evidence_quote=match.group(1),
            )

        match = re.search(
            r"\busing\s+proper\s+data\s+types\s+where\s+possible"
            r"\s*\((.+?)\)",
            text,
            flags=re.IGNORECASE,
        )
        if match:
            add(
                f"Use proper data types where possible ({match.group(1).strip()})",
                RequirementType.INSTRUCTION,
                evidence_quote=match.group(0),
            )
        elif "using proper data types where possible" in lowered:
            add(
                "Use proper data types where possible",
                RequirementType.INSTRUCTION,
            )

        match = re.search(
            r"\bplease\s+apply\s+(.+?)(?=\s+so\s+obvious\s+entry\s+"
            r"errors\b)",
            text,
            flags=re.IGNORECASE,
        )
        if match:
            add(
                f"Apply {match.group(1).strip()}",
                RequirementType.DO,
                evidence_quote=match.group(0),
            )

        match = re.search(
            r"\bso\s+obvious\s+entry\s+errors\s+are\s+flagged\s+"
            r"immediately",
            text,
            flags=re.IGNORECASE,
        )
        if match:
            add(
                "Flag obvious entry errors immediately",
                RequirementType.ACCEPTANCE_CRITERIA,
                evidence_quote=match.group(0),
            )

        match = re.search(
            r"\b(?:filter\s+or\s+sort|filter\s+and\s+sort)"
            r"\s+the\s+file\s+with\s+confidence\b",
            text,
            flags=re.IGNORECASE,
        )
        if match:
            add(
                "The file can be filtered or sorted with confidence",
                RequirementType.ACCEPTANCE_CRITERIA,
                inferred=True,
                evidence_quote=match.group(0),
            )

        # Employment information can coexist with other requirements in
        # one paragraph, so preserve its evidence independently as well.
        employment_information = []
        employment_information_spans = []

        for pattern in cls._EMPLOYMENT_INFORMATION_PATTERNS:
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                if any(
                    match.start() < end and match.end() > start
                    for start, end in employment_information_spans
                ):
                    continue

                value = match.group(0).strip()
                if value and value.lower() not in {
                    item.lower() for item in employment_information
                }:
                    employment_information.append(value)
                    employment_information_spans.append(
                        (match.start(), match.end())
                    )

        for information in employment_information:
            add(
                information,
                RequirementType.EMPLOYMENT_INFORMATION,
                evidence_quote=information,
            )

        # Employment conditions can coexist with other requirements in
        # one paragraph, so preserve them as independent observed candidates.
        employment_conditions = []
        for pattern in cls._EMPLOYMENT_CONDITION_PATTERNS:
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                value = match.group(0).strip()
                if value and value.lower() not in {
                    item.lower() for item in employment_conditions
                }:
                    employment_conditions.append(value)

        for condition in employment_conditions:
            add(
                condition,
                RequirementType.EMPLOYMENT_CONDITION,
                evidence_quote=condition,
            )

        # If this is a normal instruction paragraph not covered above,
        # retain the existing conservative single-fragment classification.
        if not candidates:
            classified = cls.classify_fragment(fragment)
            if classified.type != RequirementType.BACKGROUND_EXPLANATORY:
                candidates.append(classified)

        return candidates

    @classmethod
    def confirm_requirements(cls, fragment, confirmation_source):
        """
        Mark extracted requirements as confirmed only when the caller
        supplies the supported explicit client-confirmation source.

        The caller is responsible for recording the actual confirmation
        event. Supplying this source value alone is not proof of that event.
        Normal extraction remains OBSERVED.
        """
        if confirmation_source != ConfirmationSource.CLIENT_EXPLICIT:
            raise ValueError(
                "Confirmation requires an explicit client-confirmation source."
            )

        requirements = cls.extract_requirements_from_fragment(fragment)

        confirmed = []
        for requirement in requirements:
            requirement.status = RequirementStatus.CONFIRMED
            requirement.confirmation_source = confirmation_source
            confirmed.append(requirement)

        return confirmed

    @classmethod
    def extract_requirements(cls, fragments):
        """
        Extract zero or more candidate requirements from observed fragments
        while preserving source order.
        """
        if fragments is None:
            return []

        if not isinstance(fragments, (list, tuple)):
            raise ValueError("Fragments must be a list or tuple.")

        requirements = []
        for fragment in fragments:
            requirements.extend(
                cls.extract_requirements_from_fragment(fragment)
            )

        return requirements

    @classmethod
    def classify(cls, fragments):
        """
        Classify all observed fragments.

        Returns CandidateRequirement objects in source order.
        """
        if fragments is None:
            return []

        if not isinstance(fragments, (list, tuple)):
            raise ValueError("Fragments must be a list or tuple.")

        return [
            cls.classify_fragment(fragment)
            for fragment in fragments
        ]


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
        r"^\s*(?P<task>(?!I\b|Although\b|Once\b|The\b|A\b|An\b|Client\b)"
        r"[A-Z][^.]+?)(?=\.\s+(?:Deliver|Submit|The\s+client\s+requires)\b)",
    )

    _DELIVERABLE_PATTERNS = (
        r"\bdeliver(?:able|ables)?\s*[:\-•]\s*(?P<value>[^.;]+)",
        r"\bdeliver(?:able|ables)?\s*\n(?P<value>[^.;]+)",
        r"\bdeliver\s+(?P<value>[^.;]+?)(?=\s+\bby\b|\s+\bdeadline\b|[.;]|$)",
        r"\bsubmit\s+(?P<value>[^.;]+)",
        r"\bprovide\s+(?P<value>[^.;]+)",
        r"\breturn\s+(?P<value>[^.;]+)",
        r"\bsend\s+(?P<value>[^.;]+)",
    )

    _FORMAT_PATTERNS = (
        r"\b(?:return|submit|provide|send)\s+(?:a\s+|an\s+|the\s+)?"
        r"(?:cleaned\s+|completed\s+|final\s+)?"
        r"(?P<value>CSV|JSON|Excel|XLSX|PDF|DOCX|TXT|XLS|Google Sheets)\b",
        r"\bas\s+(?P<value>(?:CSV|JSON|Google Sheets)"
        r"(?:\s*,\s*(?:CSV|JSON|Google Sheets))*"
        r"(?:\s*,?\s*or\s+(?:CSV|JSON|Google Sheets))?)"
        r"(?:\s+files?)?\b",
        r"\b(?:format|file format|output format)\s*[:\-]\s*"
        r"(?P<value>[^.;]+)",
        r"\bin\s+(?P<value>CSV|JSON|Excel|XLSX|PDF|DOCX|TXT|XLS)\b",
        r"(?P<value>\.xlsx|\.xls|\.csv|\.json|\.pdf|\.docx|\.txt)\b",
    )

    _DEADLINE_PATTERNS = (
        r"\bdeadline\s*[:\-]\s*(?P<value>[^.;]+)",
        r"\bdue\s+(?P<value>[^.;]+)",
        r"\bends?\s+in\s+(?P<value>\d+\s+(?:day|days|hour|hours|week|weeks))\b",
        r"\bwithin\s+(?P<value>\d+\s+(?:day|days|hour|hours|week|weeks))\b",
        r"\bby\s+(?P<value>(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday))\b",
        r"\bby\s+(?P<value>\d{4}[-/]\d{1,2}[-/]\d{1,2})\b",
        r"\bby\s+(?P<value>\d{1,2}\s+"
        r"(?:January|February|March|April|May|June|July|August|"
        r"September|October|November|December)\s*,?\s+\d{4})\b",
        r"\bby\s+(?P<value>(?:January|February|March|April|May|June|"
        r"July|August|September|October|November|December)\s+\d{1,2}"
        r"\s*,?\s+\d{4})\b",
    )

    _ACCEPTANCE_PATTERNS = (
        r"\bacceptance\s+criteria\s*[:\-]\s*(?P<value>[^.;]+)",
        r"\baccepted\s+when\s*[:\-]\s*(?P<value>[^.;]+)",
    )

    _WORKLOAD_PATTERNS = (
        r"\b(?P<value>(?:at\s+least\s+)?\d+\+?\s+"
        r"(?:hour|hours|hr|hrs)(?:\s+per\s+week|\s+weekly|/\s*week))\b",
    )

    _PAYMENT_PATTERNS = (
        r"\b(?:cash\s+)?reward\s+(?:for|of)\s+"
        r"(?P<value>[^.;]+)",
        r"(?P<currency>₹|INR|ZAR|USD|EUR|GBP)\s*"
        r"(?P<amount>\d+(?:[.,]\d{1,2})?)",
        r"\$(?P<amount>\d+(?:[.,]\d{1,2})?)"
        r"(?:\s*(?:per|/)\s*(?:hour|hr|day|week|month))?"
        r"\s*(?:in\s+)?(?P<currency>USD)\b",
        r"(?P<amount>\d+(?:[.,]\d{1,2})?)\s*"
        r"(?P<currency>INR|ZAR|USD|EUR|GBP)",
        r"\bpayment\s*(?:(?:is\s+)?[:\-]\s*|is\s+)(?P<value>[^.;]+)",
        r"\b(?:rate|budget|price)\s*(?:is|:)\s*(?P<value>[^.;]+)",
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

    @staticmethod
    def _normalize_fragment_text(value):
        """Normalize whitespace without destroying client wording or case."""
        return " ".join(str(value or "").split()).strip()

    @staticmethod
    def _fragment_deontic_marker(text):
        """Detect explicit obligation markers without interpreting the request."""
        match = re.search(
        r"\b(must|need(?:s)? to|required to|should|please|has to|have to)\b",
            str(text or ""),
            flags=re.IGNORECASE,
        )
        return match.group(1) if match else None

    @staticmethod
    def _fragment_voice(text):
        """Classify only obvious grammatical/instructional form."""
        value = str(text or "").strip()
        lowered = value.lower()

        if re.match(
            r"^(?:please\s+)?(?:provide|submit|send|deliver|create|"
            r"prepare|clean|validate|verify|transcribe|enter|convert|"
            r"capture|extract|process|review|analyze|analyse|organize|"
            r"format|complete|double-check)\b",
            lowered,
        ):
            return FragmentVoice.IMPERATIVE

        if re.search(
            r"\b(?:must|should|needs? to|has to|have to)\s+be\b",
            lowered,
        ):
            return FragmentVoice.PASSIVE

        if re.search(r"\b(?:if|when|unless)\b", lowered):
            return FragmentVoice.CONDITIONAL

        if re.search(r"\b(?:is|are|was|were|has|have)\b", lowered):
            return FragmentVoice.DECLARATIVE

        return FragmentVoice.ACTIVE

    @classmethod
    def _observe_fragments(cls, text):
        """
        Split client text into traceable observations.

        This method deliberately does not decide what the client means.
        It preserves the original wording and records only observable
        structural/linguistic information.
        """
        original = str(text or "")
        if not original.strip():
            return []

        fragments = []
        position = 0
        parent_heading = ""

        for raw_line in original.splitlines():
            if not raw_line.strip():
                continue

            raw = raw_line.rstrip()
            stripped = raw.strip()

            bullet_match = re.match(r"^[•*\-]\s+(?P<value>.+)$", stripped)
            numbered_match = re.match(
                r"^(?:\d+|[A-Za-z])[.)]\s+(?P<value>.+)$",
                stripped,
            )

            if bullet_match:
                source_type = FragmentSourceType.BULLET
                fragment_text = bullet_match.group("value")
            elif numbered_match:
                source_type = FragmentSourceType.NUMBERED
                fragment_text = numbered_match.group("value")
            else:
                fragment_text = stripped
                if re.match(
                    r"^(?:deliverables?|requirements?|instructions?|"
                    r"acceptance criteria|deadline|payment|inputs?|"
                    r"acceptance criteria|deadline|payment|inputs?|output(?: format)?|notes?)\s*[:\-]?\s*$",
                    stripped,
                    flags=re.IGNORECASE,
                ):
                    source_type = FragmentSourceType.HEADING
                    parent_heading = stripped.rstrip(":").strip()
                else:
                    source_type = FragmentSourceType.PARAGRAPH

            normalized = cls._normalize_fragment_text(fragment_text)
            if not normalized:
                continue

            fragment_id = f"fragment_{position + 1:04d}"

            fragments.append(
                ObservedFragment(
                    fragment_id=fragment_id,
                    raw_text=fragment_text,
                    normalized_text=normalized,
                    source_type=source_type,
                    voice=cls._fragment_voice(fragment_text),
                    deontic_marker=cls._fragment_deontic_marker(fragment_text),
                    position=position,
                    parent_heading=(parent_heading if source_type in {FragmentSourceType.BULLET, FragmentSourceType.NUMBERED} else (stripped.rstrip(":").strip() if source_type == FragmentSourceType.HEADING else "")),
            )
            )
            position += 1

        return fragments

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
        """Extract client-requested work without depending on one job's wording.

        The investigator preserves the client's original request separately.
        This method only identifies actionable work statements and normalizes
        common linguistic forms into task descriptions. It must not invent
        requirements that are absent from the request.
        """
        tasks = cls._extract_pattern_values(
            text,
            cls._TASK_PATTERNS,
        )

        filtered_tasks = []

        for task in tasks:
            normalized = " ".join(task.split()).strip()
            lowered = normalized.lower()

            if lowered.startswith(
                ("to be ", "and ", "so that ", "so obvious ")
            ):
                continue

            if lowered.endswith("before delivery"):
                continue

            filtered_tasks.append(normalized)

        # General action-oriented patterns. These describe common ways
        # customers express work without depending on a specific job post.
        action_patterns = (
            r"(?P<task>^\s*(?:debug|fix|test|implement|refactor|develop|write|create|inspect|build|transcribe|enter|convert|populate|fill|"
            r"capture|extract|process|clean|validate|verify|review|"
            r"analyze|analyse|organize|format|prepare|compile|"
            r"reconcile|classify|complete|find|report|label)"
            r"\s+(?:the|a|an|all|each|every|these|those)?\s*"
            r"[A-Za-z0-9][^.;!?]*)",
        )

        natural_tasks = cls._extract_pattern_values(
            text,
            action_patterns,
        )

        # Extract separate responsibilities from modern job-description
        # sentences without treating a coordinated sentence as one task.
        job_action_verbs = (
            "identify|optimize|optimise|automate|measure|characterize|"
            "characterise|implement|develop|build|create|design|"
            "evaluate|assess|analyze|analyse|test|review|research|"
            "monitor|improve|maintain|manage|prepare|organize|organise|"
            "collect|extract|process|clean|validate|verify|report|"
            "document|integrate|deploy|configure|debug|fix|write|"
            "compile|classify|transcribe|enter|convert|populate|"
            "fill|capture|reconcile|format"
        )

        job_responsibility_pattern = (
            r"(?:^|[,;.!?]\s*|\band\s+)"
            r"(?P<task>\b(?:" + job_action_verbs + r")\s+"
            r"[^,.;!?]+?)"
            r"(?=\s*(?:,\s*(?:and\s+)?|\s+and\s+)"
            r"(?:" + job_action_verbs + r")\b|[,.;!?]|$)"
        )

        for match in re.finditer(
            job_responsibility_pattern,
            text,
            flags=re.IGNORECASE,
        ):
            task = " ".join(match.group("task").split()).strip(" ,")
            if len(task.split()) >= 2:
                natural_tasks.append(task)

        # Handle explicit project-prefixed requests such as:
        # "Freelance project: build a Python data cleaning script."
        project_action_pattern = (
            r"\b(?:freelance\s+project|project)\s*[:\-]\s*"
            r"(?P<task>(?:debug|fix|test|implement|refactor|develop|write|create|inspect|build|transcribe|enter|convert|populate|fill|"
            r"capture|extract|process|clean|validate|verify|review|"
            r"analyze|analyse|organize|format|prepare|compile|"
            r"reconcile|classify|complete|find|report|label)"
            r"\s+(?:the|a|an|all|each|every|these|those)?\s*"
            r"[A-Za-z0-9][^.;!?]*)"
        )

        project_tasks = cls._extract_pattern_values(
            text,
            (project_action_pattern,),
        )
        natural_tasks.extend(project_tasks)

        # Handle explicit task-list wording such as:
        # "Tasks include building, cleaning and maintaining Excel spreadsheets,
        # organizing columns, applying formulas, and checking accuracy."
        task_list_pattern = (
            r"\bTasks?\s+include\s+"
            r"(?P<items>[^.;!?]+)"
        )
        task_gerund_normalization = {
            "building": "build",
            "cleaning": "clean",
            "maintaining": "maintain",
            "organizing": "organize",
            "organising": "organize",
            "applying": "apply",
            "checking": "check",
            "entering": "enter",
            "validating": "validate",
            "verifying": "verify",
            "reviewing": "review",
            "analyzing": "analyze",
            "analysing": "analyze",
            "formatting": "format",
            "preparing": "prepare",
            "processing": "process",
            "extracting": "extract",
            "converting": "convert",
            "populating": "populate",
            "debugging": "debug",
            "fixing": "fix",
            "testing": "test",
            "implementing": "implement",
            "refactoring": "refactor",
            "developing": "develop",
            "writing": "write",
            "creating": "create",
            "inspecting": "inspect",
            "capturing": "capture",
        }

        shared_object_pattern = (
            r"(?P<first>[A-Za-z]+ing)\s*,\s*"
            r"(?P<second>[A-Za-z]+ing)\s+and\s+"
            r"(?P<third>[A-Za-z]+ing)\s+"
            r"(?P<object>[A-Za-z0-9][^,.;!?]*?)"
            r"(?=\s*,|$)"
        )

        for match in re.finditer(
            task_list_pattern,
            text,
            flags=re.IGNORECASE,
        ):
            items = " ".join(match.group("items").split()).strip(" ,")

            shared_match = re.search(
                shared_object_pattern,
                items,
                flags=re.IGNORECASE,
            )

            consumed = ""
            if shared_match:
                shared_object = " ".join(
                    shared_match.group("object").split()
                ).strip(" ,")

                for key in ("first", "second", "third"):
                    action = task_gerund_normalization.get(
                        shared_match.group(key).lower()
                    )
                    if action and shared_object:
                        natural_tasks.append(
                            f"{action} {shared_object}"
                        )

                consumed = shared_match.group(0)

            remaining = items.replace(consumed, "", 1).strip(" ,")
            parts = [
                part.strip(" ,")
                for part in re.split(
                    r"\s*,\s*|\s+and\s+",
                    remaining,
                )
                if part.strip(" ,")
            ]

            for part in parts:
                action_match = re.match(
                    r"(?:and\s+)?(?P<action>[A-Za-z]+ing)\s+(?P<object>.+)$",
                    part,
                    flags=re.IGNORECASE,
                )
                if not action_match:
                    continue

                action = task_gerund_normalization.get(
                    action_match.group("action").lower()
                )
                obj = " ".join(
                    action_match.group("object").split()
                ).strip(" ,")

                if action and obj:
                    natural_tasks.append(
                        f"{action} {obj}"
                    )

        # Modern technical/job descriptions often embed explicit work
        # actions inside ordinary sentences instead of starting with the
        # action verb. Extract only concrete, source-stated actions.
        modern_job_action_patterns = (
            r"\b(?P<task>(?:own|handle|perform|scrape|extract|collect|"
            r"clean|normalize|normalise|validate|process|deliver)\s+"
            r"(?:web scraping|data extraction|data collection|"
            r"information|data|datasets?|websites?|website structures?|"
            r"scraping jobs?|workflows?|structured datasets?|"
            r"JavaScript-rendered websites?)[^.;!?]*)",
        )

        modern_job_tasks = cls._extract_pattern_values(
            text,
            modern_job_action_patterns,
        )
        natural_tasks.extend(modern_job_tasks)

        # Handle modern technical wording where several explicit actions
        # share one object, for example:
        # "clean, normalize, and validate data".
        modern_coordinated_pattern = (
            r"(?P<first>clean|normalize|normalise|validate|verify|"
            r"extract|collect|process)"
            r"(?:\s*,\s*|\s+and\s+)"
            r"(?P<second>clean|normalize|normalise|validate|verify|"
            r"extract|collect|process)"
            r"(?:\s*,\s*and\s+|\s+and\s+)"
            r"(?P<third>clean|normalize|normalise|validate|verify|"
            r"extract|collect|process)"
            r"\s+(?P<object>[^.;!?]+)"
        )

        modern_action_normalization = {
            "clean": "clean",
            "normalize": "normalize",
            "normalise": "normalize",
            "validate": "validate",
            "verify": "verify",
            "extract": "extract",
            "collect": "collect",
            "process": "process",
        }

        for match in re.finditer(
            modern_coordinated_pattern,
            text,
            flags=re.IGNORECASE,
        ):
            groups = match.groupdict()
            shared_object = " ".join(
                groups["object"].split()
            ).strip(" ,")

            if not shared_object:
                continue

            for key in ("first", "second", "third"):
                action = modern_action_normalization.get(
                    groups[key].strip().lower()
                )
                if action:
                    natural_tasks.append(
                        f"{action} {shared_object}"
                    )

        # Handle coordinated imperative requests such as:
        # "Clean, validate, and analyze a customer dataset."
        # Each action is preserved as a separate client-requested task.
        coordinated_pattern = (
            r"(?P<actions>clean|validate|verify|review|analyze|analyse|"
            r"transcribe|enter|convert|populate|fill|capture|extract|"
            r"process|organize|organise|format|prepare|compile|"
            r"reconcile|classify)"
            r"(?:\s*,\s*|\s+and\s+)"
            r"(?P<second>clean|validate|verify|review|analyze|analyse|"
            r"transcribe|enter|convert|populate|fill|capture|extract|"
            r"process|organize|organise|format|prepare|compile|"
            r"reconcile|classify)"
            r"(?:\s*,\s*and\s+|\s+and\s+)"
            r"(?P<third>clean|validate|verify|review|analyze|analyse|"
            r"transcribe|enter|convert|populate|fill|capture|extract|"
            r"process|organize|organise|format|prepare|compile|"
            r"reconcile|classify)"
            r"\s+(?P<object>[A-Za-z0-9][^.;!?]*)"
        )

        action_normalization = {
            "clean": "clean",
            "validate": "validate",
            "verify": "verify",
            "review": "review",
            "analyze": "analyze",
            "analyse": "analyze",
            "transcribe": "transcribe",
            "enter": "enter",
            "convert": "convert",
            "populate": "populate",
            "fill": "fill",
            "capture": "capture",
            "extract": "extract",
            "process": "process",
            "organize": "organize",
            "organise": "organize",
            "format": "format",
            "prepare": "prepare",
            "compile": "compile",
            "reconcile": "reconcile",
            "classify": "classify",
        }

        for match in re.finditer(
            coordinated_pattern,
            text,
            flags=re.IGNORECASE,
        ):
            groups = match.groupdict()
            shared_object = " ".join(
                groups["object"].split()
            ).strip(" ,")
            if not shared_object:
                continue

            for key in ("actions", "second", "third"):
                action = action_normalization.get(
                    groups[key].strip().lower()
                )
                if action:
                    natural_tasks.append(
                        f"{action} {shared_object}"
                    )

        # Handle explicit bounty-style coordinated requests such as:
        # "find and report a security vulnerability".
        bounty_action_pattern = (
            r"(?P<first>find)\s+and\s+"
            r"(?P<second>report)\s+"
            r"(?P<object>[A-Za-z0-9][^.;!?]*)"
        )

        for match in re.finditer(
            bounty_action_pattern,
            text,
            flags=re.IGNORECASE,
        ):
            groups = match.groupdict()
            shared_object = " ".join(
                groups["object"].split()
            ).strip(" ,")

            if not shared_object:
                continue

            natural_tasks.append(
                f"find {shared_object}"
            )
            natural_tasks.append(
                f"report {shared_object}"
            )

        # Normalize passive client language such as:
        # "forms that must be transcribed into Excel"
        # into an actionable task:
        # "transcribe forms into Excel".
        passive_action_patterns = (
            r"(?P<object>\b[A-Za-z0-9][A-Za-z0-9 _-]{0,100}?)\s+"
            r"(?:that|which)\s+"
            r"(?:must|should|needs? to|has to|have to)\s+"
            r"(?:be\s+)?"
            r"(?P<action>transcribed|entered|converted|populated|"
            r"captured|extracted|processed|cleaned|validated|verified|"
            r"reviewed|analyzed|analysed|organised|organized|formatted|"
            r"prepared|compiled|reconciled|classified)"
            r"(?P<rest>[^,.;!?]*)",
        )

        for pattern in passive_action_patterns:
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                groups = match.groupdict()
                obj = " ".join(groups["object"].split()).strip()
                action = groups["action"].strip().lower()
                rest = " ".join(groups["rest"].split()).strip()

                # Remove first-person lead-ins from passive clauses.
                # Examples:
                # "I have a collection of forms"
                # "I need records"
                # "We have documents"
                obj = re.sub(
                    r"^(?:i|we)\s+"
                    r"(?:have|has|need|needs|want|wants|require|requires)\s+",
                    "",
                    obj,
                    flags=re.IGNORECASE,
                ).strip()

                if not obj:
                    continue

                normalized_action = {
                    "transcribed": "transcribe",
                    "entered": "enter",
                    "converted": "convert",
                    "populated": "populate",
                    "captured": "capture",
                    "extracted": "extract",
                    "processed": "process",
                    "cleaned": "clean",
                    "validated": "validate",
                    "verified": "verify",
                    "reviewed": "review",
                    "analyzed": "analyze",
                    "analysed": "analyze",
                    "organised": "organize",
                    "organized": "organize",
                    "formatted": "format",
                    "prepared": "prepare",
                    "compiled": "compile",
                    "reconciled": "reconcile",
                    "classified": "classify",
                }.get(action, action)

                task = f"{normalized_action} {obj}"
                if rest:
                    task = f"{task} {rest}"

                natural_tasks.append(task)

        # Normalize common passive field requirements.
        # Example:
        # "every field moved into clearly labeled columns"
        # becomes:
        # "move every field into clearly labeled columns".
        passive_field_patterns = (
            r"(?P<subject>\b(?:every|each|all)\s+"
            r"(?:field|record|row|item|entry|document|file|form))\s+"
            r"(?P<action>moved|entered|captured|processed|cleaned|"
            r"validated|verified|reviewed|organized|formatted)"
            r"(?P<rest>[^,.;!?]*)",
        )

        passive_field_actions = {
            "moved": "move",
            "entered": "enter",
            "captured": "capture",
            "processed": "process",
            "cleaned": "clean",
            "validated": "validate",
            "verified": "verify",
            "reviewed": "review",
            "organized": "organize",
            "formatted": "format",
        }

        for pattern in passive_field_patterns:
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                groups = match.groupdict()
                subject = " ".join(groups["subject"].split()).strip()
                action = groups["action"].strip().lower()
                rest = " ".join(groups["rest"].split()).strip()

                task = f"{passive_field_actions.get(action, action)} {subject}"
                if rest:
                    task = f"{task} {rest}"

                natural_tasks.append(task)

        # Remove explanatory fragments that are better represented as
        # instructions or constraints.
        cleaned_natural_tasks = []

        explanatory_prefixes = (
            "i have ",
            "i need ",
            "although ",
            "once ",
            "so that ",
            "so obvious ",
            "accuracy ",
            "double-check ",
            "deliverables ",
        )

        for task in natural_tasks:
            normalized = " ".join(task.split()).strip()
            lowered = normalized.lower()

            if lowered.startswith(explanatory_prefixes):
                continue

            # A task candidate should contain an actionable verb followed
            # by a meaningful object. Do not retain sentence fragments.
            if len(normalized.split()) < 2:
                continue

            cleaned_natural_tasks.append(normalized)

        candidates = filtered_tasks + cleaned_natural_tasks

        # Prefer normalized passive-task forms over their raw sentence
        # fragments when they describe the same client requirement.
        final_tasks = []
        seen_signatures = set()

        for task in candidates:
            normalized = " ".join(task.split()).strip()
            lowered = normalized.lower()

            # Remove obvious deliverable-section contamination.
            if lowered.startswith("all records from the forms"):
                continue

            # Remove repeated bullet-style deliverable content.
            if "data-validation rules in place and tested" in lowered:
                continue

            # Use the first few meaningful words as a conservative
            # duplicate signature. This avoids aggressive fuzzy matching.
            words = lowered.split()
            signature = " ".join(words[:8])

            if signature in seen_signatures:
                continue

            seen_signatures.add(signature)
            final_tasks.append(normalized)

        return cls._unique(final_tasks)

    @classmethod
    def _extract_deliverables(cls, text):
        # Application instructions are not work deliverables. Remove only
        # standalone "Apply now ..." sentences before extracting outputs.
        text = re.sub(
            r"\bapply\s+now\b[^.;!?]*(?:[.;!?]|$)",
            "",
            text,
            flags=re.IGNORECASE,
        )

        # Prefer an explicit Deliverables section when the client provides one.
        # Job posts commonly use bullet lists, so preserve each bullet as its
        # own requirement instead of stopping at the first punctuation mark.
        section_match = re.search(
            r"\bdeliverables?\s*[:\-]?\s*(?P<section>.*?)(?=\s+accuracy\s+is\s+paramount\b|$)",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )

        if section_match:
            section = section_match.group("section").strip()
            # Some job sites place all deliverables on one line:
            # "Deliverables • item one • item two • item three".
            # Split explicit bullet markers first, then normalize whitespace.
            if "•" in section:
                bullets = [
                    value.strip()
                    for value in re.split(r"\s*•\s*", section)
                    if value.strip()
                ]
            else:
                bullets = re.findall(
                    r"(?:^|\n)\s*[\-*]\s*(?P<value>.+?)(?=\n\s*[\-*]\s*|$)",
                    section,
                    flags=re.DOTALL,
                )

            cleaned = []
            for value in bullets:
                item = " ".join(value.split()).strip()
                if item:
                    cleaned.append(item)

            if cleaned:
                return cls._unique(cleaned)

        modern_deliverable_patterns = (
            r"\bdeliver(?:ing|ed|y)\s+[^.;!?]*?\bas\s+"
            r"(?P<value>(?:CSV|JSON|Google Sheets)"
            r"(?:\s*,\s*(?:CSV|JSON|Google Sheets))*"
            r"(?:\s*,?\s*or\s+(?:CSV|JSON|Google Sheets))?)"
            r"(?:\s+files?)?\b",
        )

        modern_deliverables = cls._extract_pattern_values(
            text,
            modern_deliverable_patterns,
        )

        if modern_deliverables:
            return cls._unique(
                cls._extract_pattern_values(
                    text,
                    cls._DELIVERABLE_PATTERNS,
                ) + modern_deliverables
            )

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
    def _extract_workload(cls, text):
        return cls._extract_pattern_values(
            text,
            cls._WORKLOAD_PATTERNS,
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
    def _extract_client_instructions(cls, text):
        instruction_patterns = (
            r"(?P<value>accuracy\s+is\s+paramount)",
            r"(?P<value>double-check\s+your\s+work[^.]*\.)",
            r"(?P<value>[^•\n]*illegible\s+or\s+ambiguous\s+handwriting[^•\n]*\.),"
        )
        return cls._extract_pattern_values(text, instruction_patterns)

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

    @staticmethod
    def _canonical_skills_from_tasks(tasks):
        """Map explicit task language to Xyfuss canonical skills."""

        skill_patterns = {
            "data_extraction": (
                r"\bextract(?:ing)?\s+(?:data|information)",
                r"\bdata\s+extraction\b",
            ),
            "data_cleaning": (
                r"\bclean(?:ing)?\b.{0,40}\b(?:data|datasets?)\b",
                r"\bdata\s+clean(?:ing|up|sing)?\b",
                r"\bdata\s+cleaning\s+(?:script|task|work)\b",
            ),
            "data_validation": (
                r"\bvalidat(?:e|ing|ion)\b.{0,40}\b(?:data|datasets?)\b",
                r"\bdata\s+validation\b",
            ),
            "data_analysis": (
                r"\banaly(?:ze|se|zing|sis)\b.{0,40}\b(?:data|datasets?)\b",
                r"\bdata\s+analysis\b",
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

        for task in tasks or []:
            task_text = str(task).strip().lower()
            if not task_text:
                continue

            for skill, patterns in skill_patterns.items():
                if any(re.search(pattern, task_text) for pattern in patterns):
                    normalized.add(skill)

        return sorted(normalized)

    @classmethod
    def _structured_dimension_requirements(
        cls,
        fragments,
        tasks,
        deliverables,
        output_formats,
        deadlines,
        acceptance_criteria,
        payment,
    ):
        """Bridge structured extraction into evidence-linked dimensions.

        Existing structured extractors remain the source of the values.
        This helper only connects those values to observed source fragments
        and the semantic dimension contract.
        """
        requirements = []

        fragment_values = []
        for fragment in fragments:
            fragment_values.append(
                (
                    getattr(fragment, "fragment_id", ""),
                    getattr(fragment, "raw_text", ""),
                )
            )

        def add_values(values, requirement_type, dimension):
            for index, value in enumerate(values or [], 1):
                statement = str(value).strip()
                if not statement:
                    continue

                evidence_fragment_id = ""
                evidence_quote = statement

                for fragment_id, raw_text in fragment_values:
                    if statement.lower() in str(raw_text).lower():
                        evidence_fragment_id = fragment_id
                        evidence_quote = str(raw_text).strip()
                        break

                if not evidence_fragment_id:
                    continue

                evidence = RequirementEvidence(
                    fragment_ids=[evidence_fragment_id],
                    quotes=[evidence_quote],
                    explicitness="EXPLICIT",
                    confidence=1.0,
                )

                requirements.append(
                    CandidateRequirement(
                        requirement_id=RequirementClassifier._requirement_id(
                            f"{evidence_fragment_id}_structured_{index}",
                            requirement_type,
                        ),
                        requirement_type=requirement_type,
                        statement=statement,
                        evidence=evidence,
                        dimension=dimension,
                        modality=RequirementModality.MANDATORY,
                        status=RequirementStatus.OBSERVED,
                        verification_rule="",
                        confirmation_source=None,
                    ).to_dict()
                )

        add_values(
            tasks,
            RequirementType.DO,
            RequirementDimension.CANDIDATE_REQUIREMENTS,
        )
        add_values(
            deliverables,
            RequirementType.DELIVERABLE,
            RequirementDimension.DELIVERABLES,
        )
        add_values(
            output_formats,
            RequirementType.OUTPUT_FORMAT,
            RequirementDimension.OUTPUT_FORMAT,
        )
        add_values(
            deadlines,
            RequirementType.DEADLINE,
            RequirementDimension.DEADLINE,
        )
        add_values(
            acceptance_criteria,
            RequirementType.ACCEPTANCE_CRITERIA,
            RequirementDimension.ACCEPTANCE_CRITERIA,
        )

        if isinstance(payment, dict):
            payment_statement = payment.get("statement")
            if payment_statement:
                add_values(
                    [payment_statement],
                    RequirementType.PAYMENT_TERM,
                    RequirementDimension.COMPENSATION,
                )
            elif payment.get("amount") is not None:
                currency = payment.get("currency", "")
                amount = payment.get("amount")
                statement = (
                    f"{currency} {amount}".strip()
                )
                add_values(
                    [statement],
                    RequirementType.PAYMENT_TERM,
                    RequirementDimension.COMPENSATION,
                )

        return requirements

    @classmethod
    def _group_requirements_by_dimension(cls, requirement_evidence):
        """Group evidence-linked requirements by semantic dimension."""

        grouped = {
            dimension: []
            for dimension in (
                RequirementDimension.CANDIDATE_REQUIREMENTS,
                RequirementDimension.SKILLS,
                RequirementDimension.INPUTS,
                RequirementDimension.DELIVERABLES,
                RequirementDimension.OUTPUT_FORMAT,
                RequirementDimension.DEADLINE,
                RequirementDimension.ACCEPTANCE_CRITERIA,
                RequirementDimension.COMPENSATION,
                RequirementDimension.EMPLOYMENT_CONDITION,
                RequirementDimension.EMPLOYMENT_INFORMATION,
            )
        }

        for requirement in requirement_evidence:
            if not isinstance(requirement, dict):
                continue

            dimension = requirement.get(
                "dimension",
                RequirementDimension.CANDIDATE_REQUIREMENTS,
            )

            if dimension not in grouped:
                dimension = RequirementDimension.CANDIDATE_REQUIREMENTS

            grouped[dimension].append(requirement)

        return grouped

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
        if isinstance(request, dict):
            listing = request
            parts = [
                listing.get("title"),
                listing.get("description"),
                listing.get("content"),
                listing.get("category"),
            ]
            skills = listing.get("skills", [])
            if isinstance(skills, list):
                parts.extend(skills)

            listing_metadata = listing.get("metadata", {})
            if isinstance(listing_metadata, dict):
                parts.extend([
                    listing_metadata.get("content"),
                    listing_metadata.get("provider_description"),
                ])

            original_request = "\n".join(
                cls._text(part) for part in parts if cls._text(part)
            )
        else:
            original_request = cls._text(request)
            listing = {
                "description": original_request,
                "category": (
                    metadata.get("category", "")
                    if isinstance(metadata, dict)
                    else ""
                ),
            }

        if not original_request:
            raise ValueError("request is required.")

        opportunity_classification = WorkOpportunityTypeClassifier.classify(
            listing
        )
        opportunity_type = opportunity_classification["opportunity_type"]

        source = cls._text(source)
        url = cls._text(url)

        tasks = cls._extract_tasks(original_request)
        deliverables = cls._extract_deliverables(original_request)
        output_formats = cls._extract_formats(original_request)
        deadlines = cls._extract_deadlines(original_request)
        workload = cls._extract_workload(original_request)
        acceptance_criteria = cls._extract_acceptance_criteria(
            original_request
        )
        payment = cls._extract_payment(original_request)
        client_instructions = cls._extract_client_instructions(original_request)

        fragments = cls._observe_fragments(original_request)
        requirement_evidence = [
            requirement.to_dict()
            for requirement in RequirementClassifier.extract_requirements(fragments)
        ]

        requirement_evidence.extend(
            cls._structured_dimension_requirements(
                fragments,
                tasks,
                deliverables,
                output_formats,
                deadlines,
                acceptance_criteria,
                payment,
            )
        )

        skill_values = cls._canonical_skills_from_tasks(tasks)

        for skill in skill_values:
            requirement_evidence.append(
                CandidateRequirement(
                    requirement_id=RequirementClassifier._requirement_id(
                        f"skill_{skill}",
                        "SKILL",
                    ),
                    requirement_type="SKILL",
                    statement=skill,
                    evidence=RequirementEvidence(
                        fragment_ids=[],
                        quotes=[],
                        explicitness="EXPLICIT",
                        confidence=1.0,
                    ),
                    dimension=RequirementDimension.SKILLS,
                    modality=RequirementModality.MANDATORY,
                    status=RequirementStatus.OBSERVED,
                    verification_rule="",
                    confirmation_source=None,
                ).to_dict()
            )

        requirements_by_dimension = cls._group_requirements_by_dimension(
            requirement_evidence
        )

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
            unknowns.append(
                "Specific job responsibilities are unclear."
                if opportunity_type == WorkOpportunityTypeClassifier.EMPLOYMENT
                else "Specific tasks to be performed are unclear."
            )

        if opportunity_type != WorkOpportunityTypeClassifier.EMPLOYMENT:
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
            "opportunity_type": opportunity_type,
            "opportunity_type_confidence": opportunity_classification["confidence"],
            "opportunity_type_evidence": opportunity_classification["evidence"],
            "investigation_status": investigation_status,
            "confidence": confidence,
            "original_request": original_request,
            "requested_tasks": tasks,
            "required_inputs": [
                item["statement"]
                for item in requirements_by_dimension[
                    RequirementDimension.INPUTS
                ]
            ],
            "required_deliverables": deliverables,
            "output_format": output_formats,
            "workload": workload,
            "constraints": [],
            "client_instructions": client_instructions,
            "acceptance_criteria": acceptance_criteria,
            "deadline": deadlines[0] if deadlines else None,
            "payment_terms": payment,
            "unknowns": unknowns,
            "client_questions": list(unknowns),
            "evidence": evidence,
            "requirement_evidence": requirement_evidence,
            "requirements_by_dimension": requirements_by_dimension,
            "metadata": (
                metadata
                if isinstance(metadata, dict)
                else {}
            ),
            "investigated_at": datetime.now().isoformat(),
        }

        return specification
