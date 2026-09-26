import json
import os
from urllib.parse import urlparse


class WebDataExtractionExecutor:
    """
    Controlled executor for approved public web-data extraction.

    Version 1 supports explicitly supplied HTTP/HTTPS URLs and JSON-LD
    structured data. It delegates retrieval to GlobalCollector and
    data-quality processing to DataJobOrchestrator.

    This executor does not decide legitimacy, client acceptance,
    payment, approval, or truth verification.
    """

    VERSION = "1.0"

    def __init__(
        self,
        collector,
        data_job_orchestrator,
        runtime_path_policy,
        evidence_engine=None,
        audit_log=None,
    ):
        if collector is None:
            raise ValueError("GlobalCollector is required.")
        if data_job_orchestrator is None:
            raise ValueError("DataJobOrchestrator is required.")
        if runtime_path_policy is None:
            raise ValueError("RuntimePathPolicy is required.")

        self.collector = collector
        self.data_job_orchestrator = data_job_orchestrator
        self.runtime_path_policy = runtime_path_policy
        self.evidence_engine = evidence_engine
        self.audit_log = audit_log
        self.last_execution = None

    @staticmethod
    def _normalize_urls(urls):
        if isinstance(urls, str):
            urls = [urls]

        if not isinstance(urls, (list, tuple)):
            raise ValueError("URLs must be provided as a string or list.")

        normalized = []
        for url in urls:
            value = str(url).strip()
            if not value:
                raise ValueError("Web extraction URL cannot be empty.")

            parsed = urlparse(value)
            if parsed.scheme not in {"http", "https"}:
                raise ValueError(
                    "Web extraction supports only HTTP and HTTPS URLs."
                )

            if not parsed.netloc:
                raise ValueError("Web extraction URL must include a host.")

            if value not in normalized:
                normalized.append(value)

        if not normalized:
            raise ValueError("At least one web extraction URL is required.")

        return normalized

    def _record_observation(self, url, records):
        if self.evidence_engine is None:
            return None

        return self.evidence_engine.create_record(
            source=url,
            observation=(
                f"Public web resource produced {len(records)} "
                "structured JSON-LD record(s)."
            ),
            classification="observation",
            confidence="LOW",
            verification="unverified",
        )

    def _audit(self, event, data):
        if self.audit_log is not None:
            self.audit_log.record(
                event,
                category="work_execution",
                data=data,
            )

    def run(
        self,
        urls,
        output_path,
        report_path=None,
        max_pages=5,
        max_records_per_page=50,
    ):
        """
        Extract bounded JSON-LD records from explicitly supplied URLs.

        The raw dataset and data-quality outputs must remain inside the
        configured runtime workspace.
        """
        normalized_urls = self._normalize_urls(urls)

        max_pages = int(max_pages)
        max_records_per_page = int(max_records_per_page)

        if max_pages <= 0:
            raise ValueError("max_pages must be greater than zero.")

        if max_records_per_page <= 0:
            raise ValueError(
                "max_records_per_page must be greater than zero."
            )

        if len(normalized_urls) > max_pages:
            raise ValueError(
                "The number of supplied URLs exceeds max_pages."
            )

        validated_output_path = self.runtime_path_policy.validate(
            output_path,
            role="output_path",
        )

        validated_report_path = None
        if report_path is not None:
            validated_report_path = self.runtime_path_policy.validate(
                report_path,
                role="report_path",
            )

        records = []
        retrievals = []
        observations = []

        for url in normalized_urls:
            observation = self.collector.collect_url(
                url,
                source_name="public_web",
                source_type="web",
            )
            retrievals.append(observation)

            retrieval_status = observation.get("retrieval", {}).get("status")
            if retrieval_status != "SUCCESS":
                continue

            content = observation.get("content", b"")
            structured = self.collector.extract_json_ld(
                observation,
                content,
                max_records=max_records_per_page,
            )

            page_records = structured.get("records", [])
            for record in page_records:
                enriched = dict(record)
                enriched["_source_url"] = url
                enriched["_source_type"] = "public_web"
                records.append(enriched)

            evidence = self._record_observation(url, page_records)
            if evidence is not None:
                observations.append(evidence)

        if not records:
            result = {
                "status": "NO_STRUCTURED_DATA",
                "execution": False,
                "records_extracted": 0,
                "urls_requested": normalized_urls,
                "retrievals": retrievals,
                "observations": observations,
            }
            self.last_execution = result
            self._audit("web_data_extraction_no_structured_data", result)
            return result

        folder = os.path.dirname(validated_output_path)
        if folder:
            os.makedirs(folder, exist_ok=True)

        with open(
            validated_output_path,
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                records,
                file,
                indent=4,
                ensure_ascii=False,
            )

        quality = self.data_job_orchestrator.run(
            input_path=validated_output_path,
            output_path=None,
            report_path=validated_report_path,
        )

        result = {
            "status": quality.get("status", "FAILED"),
            "execution": quality.get("status")
            in {"COMPLETED", "COMPLETED_WITH_VALIDATION_ERRORS"},
            "urls_requested": normalized_urls,
            "urls_retrieved": sum(
                1
                for item in retrievals
                if item.get("retrieval", {}).get("status") == "SUCCESS"
            ),
            "records_extracted": len(records),
            "raw_output_path": validated_output_path,
            "output_path": quality.get("output_path"),
            "report_path": quality.get("report_path"),
            "data_quality": quality,
            "observations": observations,
        }

        self.last_execution = result
        self._audit("web_data_extraction_completed", result)
        return result

    def status(self):
        return {
            "version": self.VERSION,
            "last_execution": self.last_execution,
        }
