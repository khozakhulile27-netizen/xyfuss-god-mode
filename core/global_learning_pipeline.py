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
        memory=None,
        processor=None,
        coordinator=None,
    ):
        self.discovery = discovery
        self.adapter = adapter
        self.collector = collector
        self.extractor = extractor
        self.evidence_evaluator = evidence_evaluator
        self.knowledge_engine = knowledge_engine
        self.memory = memory
        self.processor = processor
        self.coordinator = coordinator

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

        if self.coordinator is not None:
            run = self.coordinator.coordinate(
                topic=topic,
                objective=objective,
                categories=categories,
                priority=priority,
            )

            return {
                "request": run["request"],
                "jobs": run["jobs"],
                "coordination": run,
            }

        jobs = self.adapter.build_jobs(
            request=request,
            sources=self.discovery.list_sources(),
        )

        return {
            "request": request,
            "jobs": jobs,
        }

    def process_discovery_finding(
        self,
        job,
        observation,
        title,
        evidence_type="unknown",
        confidence="unknown",
        capability="",
    ):
        """
        Convert a collected observation into a structured finding.

        The finding is validated structurally before it can move
        downstream to insight extraction and evidence evaluation.
        """

        processor = self.processor

        if processor is None:
            raise RuntimeError(
                "Global discovery processor is not connected."
            )

        finding = processor.process(
            job=job,
            observation=observation,
            title=title,
            evidence_type=evidence_type,
            confidence=confidence,
            capability=capability,
        )

        validation = processor.validate_structure(
            finding
        )

        return {
            "finding": finding,
            "validation": validation,
        }

    def extract_finding_insight(
        self,
        finding,
        insight,
        importance="medium",
        capability="",
    ):
        """
        Convert a structurally valid discovery finding into an
        insight ready for evidence evaluation.

        This stage does not verify or store knowledge.
        """

        if not isinstance(finding, dict):
            raise TypeError("finding must be a dictionary.")

        if finding.get("status") != "STRUCTURALLY_VALID":
            raise ValueError(
                "Finding must be structurally valid before extraction."
            )

        source = finding.get("source", {})

        result = self.extractor.extract(
            observation={
                "source": source,
            },
            topic=finding.get("topic", ""),
            insight=insight,
            importance=importance,
            capability=(
                capability
                or finding.get(
                    "potential_capability",
                    "",
                )
            ),
        )

        validation = self.extractor.validate_structure(
            result
        )

        return {
            "insight": result,
            "validation": validation,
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

    def store_after_evidence(
        self,
        evaluation,
        topic,
        knowledge,
        sources,
        category="general",
        relevance="",
        capability="",
    ):
        """
        Store knowledge only when the evidence evaluator confirms
        that the stated problem was resolved and the result is
        learnable.

        This is the explicit verification-to-storage safety gate.
        """

        if not isinstance(evaluation, dict):
            raise TypeError(
                "evaluation must be a dictionary."
            )

        if not evaluation.get("problem_resolved"):
            return {
                "stored": False,
                "reason": (
                    "Evidence does not prove that the stated "
                    "problem was resolved."
                ),
                "evaluation": evaluation,
            }

        if not evaluation.get("learnable"):
            return {
                "stored": False,
                "reason": (
                    "Evidence result is not marked as learnable."
                ),
                "evaluation": evaluation,
            }

        confidence = evaluation.get(
            "confidence",
            "unknown",
        )

        stored = self.store_verified_knowledge(
            topic=topic,
            knowledge=knowledge,
            sources=[
                {
                    "source": (
                        source.get("url")
                        or source.get("source")
                        or source.get("name", "")
                    ),
                    "source_type": source.get(
                        "source_type",
                        "unknown",
                    ),
                    "observed_at": source.get(
                        "observed_at",
                    ),
                }
                if isinstance(source, dict)
                else source
                for source in sources
            ],
            category=category,
            relevance=relevance,
            capability=capability,
            confidence=confidence,
        )

        if stored.get("stored") and isinstance(
            stored.get("record"),
            dict,
        ):
            stored["record"]["verified"] = True
            stored["record"]["verification"] = {
                "status": "VERIFIED",
                "confidence": confidence,
                "evidence_gate": "PASSED",
            }

            persistence = self.persist_verified_knowledge(
                stored
            )

            stored["memory"] = persistence

        return stored

    def persist_verified_knowledge(
        self,
        stored,
    ):
        """
        Persist an evidence-approved global knowledge record
        into the existing Xyfuss Memory system.

        Persistence is refused unless the global knowledge record
        is explicitly marked VERIFIED.
        """

        if self.memory is None:
            return {
                "stored": False,
                "reason": "Memory system is not connected.",
            }

        if not isinstance(stored, dict):
            raise TypeError("stored must be a dictionary.")

        if not stored.get("stored"):
            return {
                "stored": False,
                "reason": "Global knowledge was not stored.",
            }

        record = stored.get("record")

        if not isinstance(record, dict):
            raise ValueError(
                "Stored global knowledge record is invalid."
            )

        if record.get("verified") is not True:
            return {
                "stored": False,
                "reason": "Knowledge record is not verified.",
            }

        memory_record = self.memory.record_knowledge(
            knowledge=record.get("knowledge", ""),
            source="global_learning_pipeline",
            context={
                "global_knowledge_id": record.get("id"),
                "topic": record.get("topic", ""),
                "category": record.get("category", ""),
                "relevance": record.get("relevance", ""),
                "potential_capability": record.get(
                    "potential_capability",
                    "",
                ),
                "verification": record.get(
                    "verification",
                    {},
                ),
                "provenance": record.get(
                    "provenance",
                    [],
                ),
            },
            confidence=record.get(
                "confidence",
                "unknown",
            ),
            verified=True,
        )

        return {
            "stored": True,
            "record": memory_record,
            "global_record_id": record.get("id"),
        }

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
                "processor": self.processor is not None,
            },
        }
