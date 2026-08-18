import json
import os
import tempfile
import uuid
from copy import deepcopy
from datetime import datetime


class Memory:
    """
    Structured persistent memory foundation for Xyfuss.

    The Memory system stores:
    - knowledge
    - experiences
    - solutions
    - lessons
    - decisions
    - milestones

    It preserves the original Xyfuss memory API:
    - remember()
    - recall()
    - search()
    - show_all()

    It also provides structured recording APIs for future
    intelligence and generational memory systems.
    """

    MEMORY_VERSION = 2

    RECORD_TYPES = {
        "knowledge",
        "experience",
        "solution",
        "lesson",
        "decision",
        "milestone",
    }

    def __init__(
        self,
        file_path="data/memory.json",
    ):
        self.file_path = file_path

        self.metadata = {
            "schema_version": self.MEMORY_VERSION,
            "created": datetime.now().isoformat(),
            "updated": None,
        }

        self.records = []

        self.status_state = "EMPTY"
        self.last_error = None

        self.load()

    # =================================================
    # STORAGE
    # =================================================

    def load(self):
        """
        Load persistent memory safely.

        Missing memory is different from corrupted memory.
        Legacy key/value memory is migrated automatically.
        """

        if not os.path.exists(self.file_path):
            self.status_state = "EMPTY"
            self.last_error = None
            self._ensure_directory()
            return

        try:
            with open(
                self.file_path,
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)

            if not isinstance(data, dict):
                raise ValueError(
                    "Memory root must be a JSON object."
                )

            if self._is_structured_memory(data):
                self._load_structured_memory(data)
            else:
                self._migrate_legacy_memory(data)

            validation = self.validate()

            if not validation["valid"]:
                raise ValueError(
                    "Invalid memory structure: "
                    + "; ".join(
                        validation["errors"]
                    )
                )

            self.status_state = "LOADED"
            self.last_error = None

        except (
            OSError,
            json.JSONDecodeError,
            ValueError,
            TypeError,
        ) as error:

            self.status_state = "CORRUPTED"
            self.last_error = str(error)

            self.metadata = {
                "schema_version": self.MEMORY_VERSION,
                "created": datetime.now().isoformat(),
                "updated": None,
            }

            self.records = []

    def save(self):
        """
        Persist memory atomically.

        A temporary file is written first and then moved
        into place only after the write succeeds.
        """

        validation = self.validate()

        if not validation["valid"]:
            raise ValueError(
                "Cannot save invalid memory: "
                + "; ".join(
                    validation["errors"]
                )
            )

        self._ensure_directory()

        self.metadata["schema_version"] = (
            self.MEMORY_VERSION
        )

        if not self.metadata.get("created"):
            self.metadata["created"] = (
                datetime.now().isoformat()
            )

        self.metadata["updated"] = (
            datetime.now().isoformat()
        )

        payload = {
            "name": "xyfuss_memory",
            "version": self.MEMORY_VERSION,
            "metadata": self.metadata,
            "records": self.records,
        }

        folder = os.path.dirname(
            self.file_path
        )

        directory = (
            folder
            if folder
            else "."
        )

        descriptor, temporary_path = tempfile.mkstemp(
            dir=directory,
            prefix=".xyfuss_memory_",
            suffix=".tmp",
        )

        try:
            with os.fdopen(
                descriptor,
                "w",
                encoding="utf-8",
            ) as file:

                json.dump(
                    payload,
                    file,
                    indent=4,
                    ensure_ascii=False,
                )

            os.replace(
                temporary_path,
                self.file_path,
            )

            self.status_state = "SAVED"
            self.last_error = None

            return True

        except Exception:
            try:
                os.remove(
                    temporary_path
                )
            except OSError:
                pass

            raise

    def _ensure_directory(self):
        folder = os.path.dirname(
            self.file_path
        )

        if folder:
            os.makedirs(
                folder,
                exist_ok=True,
            )

    # =================================================
    # FORMAT DETECTION
    # =================================================

    def _is_structured_memory(
        self,
        data,
    ):
        """
        Determine whether a file already uses the new
        structured memory format.
        """

        return (
            isinstance(
                data.get("records"),
                list,
            )
            and (
                "metadata" in data
                or data.get("name")
                == "xyfuss_memory"
                or data.get("version")
                == self.MEMORY_VERSION
            )
        )

    def _load_structured_memory(
        self,
        data,
    ):
        metadata = data.get(
            "metadata",
            {},
        )

        records = data.get(
            "records",
            [],
        )

        if not isinstance(
            metadata,
            dict,
        ):
            metadata = {}

        if not isinstance(
            records,
            list,
        ):
            raise ValueError(
                "Memory records must be a list."
            )

        self.metadata = {
            "schema_version": self.MEMORY_VERSION,
            "created": metadata.get(
                "created",
                datetime.now().isoformat(),
            ),
            "updated": metadata.get(
                "updated"
            ),
        }

        self.records = records

    # =================================================
    # LEGACY MIGRATION
    # =================================================

    def _migrate_legacy_memory(
        self,
        data,
    ):
        """
        Migrate the original Xyfuss key/value memory
        into structured knowledge records.

        Example:

        {
            "creator": "Sidney built Xyfuss"
        }

        becomes a knowledge record.
        """

        self.metadata = {
            "schema_version": self.MEMORY_VERSION,
            "created": datetime.now().isoformat(),
            "updated": None,
        }

        self.records = []

        if not data:
            return

        for key, value in data.items():

            record = self._build_record(
                record_type="knowledge",
                content=value,
                source="legacy_memory",
                context={
                    "legacy_key": str(key),
                },
                confidence="unknown",
                verified=False,
            )

            self.records.append(
                record
            )

        # Preserve the migration in memory immediately.
        self.save()

    # =================================================
    # RECORD CREATION
    # =================================================

    def _build_record(
        self,
        record_type,
        content,
        source="unknown",
        context=None,
        confidence="unknown",
        verified=False,
    ):
        record_type = str(
            record_type
        ).strip().lower()

        if record_type not in self.RECORD_TYPES:
            raise ValueError(
                "Unsupported memory type: "
                + record_type
            )

        if context is None:
            context = {}

        if not isinstance(
            context,
            dict,
        ):
            raise TypeError(
                "Memory context must be a dictionary."
            )

        return {
            "id": str(
                uuid.uuid4()
            ),
            "type": record_type,
            "content": content,
            "source": str(
                source
            ),
            "context": context,
            "confidence": str(
                confidence
            ).lower(),
            "verified": bool(
                verified
            ),
            "created": datetime.now().isoformat(),
            "updated": datetime.now().isoformat(),
        }

    def _append_record(
        self,
        record,
        save=True,
    ):
        validation = self.validate_record(
            record
        )

        if not validation["valid"]:
            raise ValueError(
                "Invalid memory record: "
                + "; ".join(
                    validation["errors"]
                )
            )

        self.records.append(
            record
        )

        if save:
            self.save()

        return record

    # =================================================
    # GENERIC MEMORY
    # =================================================

    def remember(
        self,
        key,
        value,
        save=True,
    ):
        """
        Preserve the original remember() API.

        Existing key/value memories become knowledge
        records instead of remaining unstructured.
        """

        key = str(
            key
        ).strip()

        if not key:
            raise ValueError(
                "Memory key is required."
            )

        existing = self._find_legacy_key(
            key
        )

        if existing is not None:
            existing["content"] = value
            existing["updated"] = (
                datetime.now().isoformat()
            )

            if save:
                self.save()

            print(
                f"\nRemembered: {key}"
            )

            return existing

        record = self._build_record(
            record_type="knowledge",
            content=value,
            source="remember",
            context={
                "key": key,
            },
            confidence="unknown",
            verified=False,
        )

        record = self._append_record(
            record,
            save=save,
        )

        print(
            f"\nRemembered: {key}"
        )

        return record

    def recall(
        self,
        key,
    ):
        """
        Recall memory by the original key.

        Also accepts a record ID.
        """

        key = str(
            key
        ).strip()

        for record in self.records:

            context = record.get(
                "context",
                {},
            )

            if (
                record.get("id")
                == key
                or context.get("key")
                == key
                or context.get("legacy_key")
                == key
            ):
                print(
                    f"\n{key}: "
                    f"{record.get('content')}"
                )

                return record

        print(
            "\nI don't know that yet."
        )

        return None

    def search(
        self,
        word,
    ):
        """
        Search memory content, metadata, context,
        source, and record type.
        """

        word = str(
            word
        ).strip().lower()

        results = []

        for record in self.records:

            searchable = " ".join(
                [
                    str(
                        record.get(
                            "content",
                            "",
                        )
                    ),
                    str(
                        record.get(
                            "source",
                            "",
                        )
                    ),
                    str(
                        record.get(
                            "type",
                            "",
                        )
                    ),
                    json.dumps(
                        record.get(
                            "context",
                            {},
                        ),
                        ensure_ascii=False,
                    ),
                ]
            ).lower()

            if word in searchable:
                results.append(
                    record
                )

        if results:
            print(
                "\n=== Search Results ==="
            )

            for record in results:
                print(
                    f"[{record['type']}] "
                    f"{record['content']}"
                )

        else:
            print(
                "\nNo matching memories found."
            )

        return results

    def show_all(self):
        """
        Display all structured memory records.
        """

        if not self.records:
            print(
                "\nMemory is empty."
            )

            return []

        print(
            "\n=== Xyfuss Memory ==="
        )

        for record in self.records:
            print(
                f"\n[{record['type']}] "
                f"{record['id']}"
            )

            print(
                "Content:",
                record.get(
                    "content"
                ),
            )

            print(
                "Source:",
                record.get(
                    "source"
                ),
            )

            print(
                "Confidence:",
                record.get(
                    "confidence"
                ),
            )

            print(
                "Verified:",
                record.get(
                    "verified"
                ),
            )

            print(
                "Created:",
                record.get(
                    "created"
                ),
            )

        return list(
            self.records
        )

    # =================================================
    # KNOWLEDGE
    # =================================================

    def record_knowledge(
        self,
        knowledge,
        source="xyfuss",
        context=None,
        confidence="medium",
        verified=False,
        save=True,
    ):
        """
        Record structured knowledge in persistent memory.

        This provides a public API for learning systems to
        persist knowledge without accessing private storage
        methods directly.
        """

        record = self._build_record(
            record_type="knowledge",
            content=knowledge,
            source=source,
            context=context,
            confidence=confidence,
            verified=verified,
        )

        return self._append_record(
            record,
            save=save,
        )

    # =================================================
    # EXPERIENCE
    # =================================================

    def record_experience(
        self,
        experience,
        source="x yfuss",
        context=None,
        confidence="medium",
        verified=False,
        save=True,
    ):
        """
        Record something Xyfuss experienced while
        analyzing or operating a system.
        """

        record = self._build_record(
            record_type="experience",
            content=experience,
            source=source,
            context=context,
            confidence=confidence,
            verified=verified,
        )

        return self._append_record(
            record,
            save=save,
        )

    # =================================================
    # SOLUTION HISTORY
    # =================================================

    def record_solution(
        self,
        problem,
        solution,
        source="xyfuss",
        context=None,
        confidence="medium",
        verified=False,
        save=True,
    ):
        """
        Record a problem and the solution used to solve it.
        """

        solution_context = (
            dict(context)
            if isinstance(
                context,
                dict,
            )
            else {}
        )

        solution_context["problem"] = problem

        record = self._build_record(
            record_type="solution",
            content=solution,
            source=source,
            context=solution_context,
            confidence=confidence,
            verified=verified,
        )

        return self._append_record(
            record,
            save=save,
        )

    # =================================================
    # LESSONS
    # =================================================

    def record_lesson(
        self,
        lesson,
        source="xyfuss",
        context=None,
        confidence="medium",
        verified=False,
        save=True,
    ):
        """
        Record a lesson learned from experience.
        """

        record = self._build_record(
            record_type="lesson",
            content=lesson,
            source=source,
            context=context,
            confidence=confidence,
            verified=verified,
        )

        return self._append_record(
            record,
            save=save,
        )

    # =================================================
    # DECISIONS
    # =================================================

    def record_decision(
        self,
        decision,
        source="xyfuss",
        context=None,
        confidence="medium",
        verified=False,
        save=True,
    ):
        """
        Record an architectural or operational decision.
        """

        record = self._build_record(
            record_type="decision",
            content=decision,
            source=source,
            context=context,
            confidence=confidence,
            verified=verified,
        )

        return self._append_record(
            record,
            save=save,
        )

    # =================================================
    # MILESTONES
    # =================================================

    def record_milestone(
        self,
        milestone,
        source="xyfuss",
        context=None,
        confidence="high",
        verified=True,
        save=True,
    ):
        """
        Record a verified Xyfuss milestone.
        """

        record = self._build_record(
            record_type="milestone",
            content=milestone,
            source=source,
            context=context,
            confidence=confidence,
            verified=verified,
        )

        return self._append_record(
            record,
            save=save,
        )

    # =================================================
    # QUERY HELPERS
    # =================================================

    def find_by_type(
        self,
        record_type,
    ):
        record_type = str(
            record_type
        ).strip().lower()

        if record_type not in self.RECORD_TYPES:
            raise ValueError(
                "Unsupported memory type: "
                + record_type
            )

        return [
            record
            for record in self.records
            if record.get("type")
            == record_type
        ]

    def verified_records(
        self,
        record_type=None,
    ):
        records = self.records

        if record_type is not None:
            records = self.find_by_type(
                record_type
            )

        return [
            record
            for record in records
            if record.get(
                "verified",
                False,
            )
        ]

    # =================================================
    # LEGACY COMPATIBILITY
    # =================================================

    def _find_legacy_key(
        self,
        key,
    ):
        for record in self.records:

            context = record.get(
                "context",
                {},
            )

            if (
                context.get("key")
                == key
                or context.get("legacy_key")
                == key
            ):
                return record

        return None

    # =================================================
    # VALIDATION
    # =================================================

    def validate_record(
        self,
        record,
    ):
        errors = []

        if not isinstance(
            record,
            dict,
        ):
            return {
                "valid": False,
                "errors": [
                    "Record must be a dictionary."
                ],
            }

        required = {
            "id",
            "type",
            "content",
            "source",
            "context",
            "confidence",
            "verified",
            "created",
            "updated",
        }

        for key in sorted(
            required
        ):
            if key not in record:
                errors.append(
                    f"Missing field: {key}"
                )

        record_type = record.get(
            "type"
        )

        if record_type not in self.RECORD_TYPES:
            errors.append(
                "Unsupported memory record type."
            )

        if not isinstance(
            record.get("context"),
            dict,
        ):
            errors.append(
                "context must be a dictionary."
            )

        if not isinstance(
            record.get("verified"),
            bool,
        ):
            errors.append(
                "verified must be a boolean."
            )

        return {
            "valid": not errors,
            "errors": errors,
        }

    def validate(self):
        """
        Validate the complete persistent memory state.
        """

        errors = []

        if not isinstance(
            self.metadata,
            dict,
        ):
            errors.append(
                "metadata must be a dictionary."
            )

        if not isinstance(
            self.records,
            list,
        ):
            errors.append(
                "records must be a list."
            )
            return {
                "valid": False,
                "errors": errors,
            }

        seen_ids = set()

        for record in self.records:

            result = self.validate_record(
                record
            )

            if not result["valid"]:
                errors.extend(
                    result["errors"]
                )

            record_id = record.get(
                "id"
            )

            if record_id in seen_ids:
                errors.append(
                    f"Duplicate record ID: "
                    f"{record_id}"
                )

            seen_ids.add(
                record_id
            )

        return {
            "valid": not errors,
            "errors": errors,
        }

    # =================================================
    # STATUS
    # =================================================

    def status(self):
        validation = self.validate()

        type_counts = {}

        for record in self.records:
            record_type = record.get(
                "type",
                "unknown",
            )

            type_counts[record_type] = (
                type_counts.get(
                    record_type,
                    0,
                )
                + 1
            )

        return {
            "file_path": self.file_path,
            "version": self.MEMORY_VERSION,
            "state": self.status_state,
            "loaded": self.status_state
            in {
                "LOADED",
                "SAVED",
            },
            "valid": validation["valid"],
            "errors": validation["errors"],
            "record_count": len(
                self.records
            ),
            "verified_records": len(
                self.verified_records()
            ),
            "record_types": type_counts,
            "last_error": self.last_error,
        }
