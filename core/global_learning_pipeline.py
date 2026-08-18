from datetime import datetime


class GlobalLearningPipeline:
    """
    Controlled global-learning pipeline for Xyfuss.

    Connects:
    - source discovery
    - source adapters
    - collection
    - knowledge extraction
    - evidence evaluation
    - knowledge storage

    External information is never treated as trusted merely because
    it was collected.
    """

    VERSION = 1

    def __init__(
        self,
        discovery,
        adapter,
        collector,
        extractor,
        evidence_evaluator,
        knowledge_engine,
    ):
        self.discovery = discovery
        self.adapter = adapter
        self.collector = collector
        self.extractor = extractor
        self.evidence_evaluator = evidence_evaluator
        self.knowledge_engine = knowledge_engine

        self.runs = []
        self.last_run = None

    def create_discovery_jobs(
        self,
        topic,
        objective,
        categories=None,
        priority="normal",
    ):
        """
        Create a discovery request and convert registered sources
        into controlled discovery jobs.
        """

        request = self.discovery.create_request(
            topic=topic,
            objective=objective,
            categories=categories,
            priority=priority,
        )

        jobs = self.adapter.build_jobs(
            request=request,
            sources=self.discovery.list_sources(),
        )

        return {
            "request": request,
            "jobs": jobs,
        }

    def record_insight(
        self,
        observation,
        topic,
        insight,
        capability="",
        importance="medium",
    ):
        """
        Convert an observation into an extractable insight.

        This stage does not automatically store knowledge.
        """

        record = self.extractor.extract(
            observation=observation,
            topic=topic,
            insight=insight,
            importance=importance,
            capability=capability,
        )

        validation = self.extractor.validate_structure(
            record
        )

        return {
            "insight": record,
            "validation": validation,
        }

    def evaluate(
        self,
        problem,
        evidence,
        check_type,
    ):
        """
        Evaluate evidence using the existing evidence evaluator.
        """

        return self.evidence_evaluator.evaluate_problem(
            problem=problem,
            evidence=evidence,
            check_type=check_type,
        )

    def store_verified_knowledge(
        self,
        topic,
        knowledge,
        sources,
        category="general",
        relevance="",
        capability="",
        confidence="unknown",
    ):
        """
        Synthesize and store derived knowledge.

        This method expects the caller to have already performed
        appropriate evidence evaluation.
        """

        record = self.knowledge_engine.synthesize(
            topic=topic,
            knowledge=knowledge,
            sources=sources,
            category=category,
            relevance=relevance,
            capability=capability,
            confidence=confidence,
        )

        stored = self.knowledge_engine.store(
            record
        )

        return stored

    def complete_run(
        self,
        topic,
        discoveries,
        learned=False,
    ):
        """
        Record the result of one global-learning cycle.
        """

        result = {
            "topic": str(topic),
            "discoveries": int(discoveries),
            "learned": bool(learned),
            "completed_at": datetime.now().isoformat(),
        }

        self.runs.append(result)
        self.last_run = result

        return result

    def status(self):
        return {
            "version": self.VERSION,
            "runs": len(self.runs),
            "has_last_run": self.last_run is not None,
            "components": {
                "discovery": self.discovery is not None,
                "adapter": self.adapter is not None,
                "collector": self.collector is not None,
                "extractor": self.extractor is not None,
                "evidence_evaluator": (
                    self.evidence_evaluator is not None
                ),
                "knowledge_engine": (
                    self.knowledge_engine is not None
                ),
            },
        }
