import re

class EvidenceEvaluator:
    """
    Evaluate execution evidence before a conclusion is accepted.

    The evaluator does not modify files and does not perform repairs.
    """

    VERSION = 1

    def __init__(self):
        self.last_evaluation = None

    def evaluate(self, evidence):
        """
        Determine whether supplied execution evidence is sufficient.
        """
        if not isinstance(evidence, dict):
            raise TypeError("Evidence must be a dictionary.")

        success = evidence.get("success", False)
        return_code = evidence.get("return_code")
        timed_out = evidence.get("timed_out", False)

        errors = []

        if timed_out:
            errors.append("Execution timed out.")

        if not success:
            errors.append("Execution was not successful.")

        if return_code != 0:
            errors.append("Execution returned a non-zero exit code.")

        if errors:
            evaluation = {
                "sufficient": False,
                "confidence": "low",
                "conclusion": "Evidence is insufficient.",
                "reasons": errors,
            }
        else:
            evaluation = {
                "sufficient": True,
                "confidence": "high",
                "conclusion": "Evidence supports successful execution.",
                "reasons": [
                    "Execution completed successfully.",
                    "Return code was zero.",
                    "Execution did not time out.",
                ],
            }

        self.last_evaluation = evaluation
        return evaluation

    def evaluate_problem(
        self,
        problem,
        evidence,
        check_type,
    ):
        """
        Determine whether a successful check actually addresses
        the stated problem.

        A successful check alone is never treated as proof that
        an unrelated problem has been resolved.
        """
        problem = str(problem).strip()
        check_type = str(check_type).strip().lower()

        check_evaluation = self.evaluate(evidence)
        check_succeeded = check_evaluation["sufficient"]

        problem_categories = []
        lowered = problem.lower()

        if (
            "syntax" in lowered
            or "syntact" in lowered
            or "python compilation" in lowered
            or "python compile" in lowered
            or "compile as python" in lowered
            or "compiles as python" in lowered
            or "compiled as python" in lowered
            or "compiled successfully" in lowered
            or "compilable" in lowered
            or "py_compile" in lowered
            or "compile check" in lowered
        ):
            problem_categories.append("syntax")

        if (
            "dependency" in lowered
            or "import" in lowered
        ):
            problem_categories.append("dependency")

        if (
            "crash" in lowered
            or "crashes" in lowered
        ):
            problem_categories.append("runtime")

        if (
            "intelligence engine" in lowered
            and (
                "runtime" in lowered
                or "startup" in lowered
                or "execution" in lowered
            )
        ):
            problem_categories.append(
                "intelligence_engine_runtime"
            )

        if (
            "evidence" in lowered
            and (
                "storage" in lowered
                or "store" in lowered
                or "stores" in lowered
                or "stored" in lowered
            )
        ):
            problem_categories.append("evidence_storage")

        if (
            ("revenue" in lowered or "customer-payment" in lowered or "customer payment" in lowered)
            and (
                "runtime" in lowered
                or "recording" in lowered
                or "record" in lowered
                or "payment" in lowered
            )
        ):
            problem_categories.append("revenue_tracking_runtime")

        if (
            ("test suite" in lowered or "test execution" in lowered)
            and (
                "project" in lowered
                or "regression" in lowered
                or "verify" in lowered
                or "verification" in lowered
                or "pass" in lowered
                or "passing" in lowered
            )
        ):
            problem_categories.append("project_test_execution")

        if (
            (
                "source" in lowered
                or "documentation" in lowered
                or "official documentation" in lowered
            )
            and (
                "reliability" in lowered
                or "reliable" in lowered
                or "authoritative" in lowered
                or "official" in lowered
                or "trustworthy" in lowered
            )
        ):
            problem_categories.append("source_reliability")

        addresses_problem = False

        # Execution success is not the same as problem resolution.
        # The evidence content must also support the requested conclusion.
        evidence_text = " ".join(
            str(evidence.get(key, ""))
            for key in ("stdout", "stderr", "output", "result", "message")
        ).strip().lower()

        evidence_supports_problem = False

        if check_type == "source_reliability":
            negative_signals = (
                "no evidence",
                "no reliable evidence",
                "insufficient evidence",
                "evidence unavailable",
                "unable to determine",
                "cannot determine",
                "could not determine",
                "not enough evidence",
            )

            reliability_signals = (
                "reliable",
                "reliability",
                "authoritative",
                "trustworthy",
                "official source",
                "official documentation",
            )

            source_signals = (
                "source",
                "documentation",
                "official documentation",
                "python documentation",
            )

            has_negative_signal = any(
                signal in evidence_text
                for signal in negative_signals
            )

            has_source_signal = any(
                signal in evidence_text
                for signal in source_signals
            )

            has_reliability_signal = any(
                signal in evidence_text
                for signal in reliability_signals
            )

            evidence_supports_problem = (
                not has_negative_signal
                and has_source_signal
                and has_reliability_signal
            )

        addresses_problem = evidence_supports_problem

        if (
            check_type == "python_compile"
            and "syntax" in problem_categories
            and check_succeeded
        ):
            addresses_problem = True

        if (
            check_type == "python_import"
            and "dependency" in problem_categories
            and check_succeeded
        ):
            # A successful import proves that the selected module
            # imports successfully. It does not by itself prove
            # that the original dependency failure was resolved.
            addresses_problem = False

        if (
            check_type == "intelligence_engine_runtime"
            and "intelligence_engine_runtime" in problem_categories
            and check_succeeded
        ):
            addresses_problem = True

        if (
            check_type == "evidence_storage"
            and "evidence_storage" in problem_categories
            and check_succeeded
        ):
            addresses_problem = True

        if (
            check_type == "revenue_tracking_runtime"
            and "revenue_tracking_runtime" in problem_categories
            and check_succeeded
        ):
            addresses_problem = True

        if (
            check_type == "project_test_execution"
            and "project_test_execution" in problem_categories
            and check_succeeded
        ):
            passing_phrases = (
                "all tests passed",
                "tests passed",
                "test passed",
            )
            failure_phrases = (
                "no tests passed",
                "0 tests passed",
                "no tests ran",
                "no tests collected",
                "collected 0 items",
                "0 tests collected",
                "interrupted",
            )

            has_positive_pass_count = bool(
                re.search(r"\b[1-9][0-9]*\s+passed\b", evidence_text)
            )
            has_passing_phrase = any(
                phrase in evidence_text
                for phrase in passing_phrases
            )
            has_failure_phrase = any(
                phrase in evidence_text
                for phrase in failure_phrases
            )
            has_nonzero_failure_count = bool(
                re.search(
                    r"\b[1-9][0-9]*\s+(?:failed|failures|errors?)\b",
                    evidence_text,
                )
            )
            has_collection_error = bool(
                re.search(r"(?m)^\s*(?:error|failed):", evidence_text)
            )

            addresses_problem = (
                (has_positive_pass_count or has_passing_phrase)
                and not has_failure_phrase
                and not has_nonzero_failure_count
                and not has_collection_error
            )

        if (
            check_type == "source_reliability"
            and "source_reliability" in problem_categories
            and check_succeeded
        ):
            # Source reliability requires supporting evidence content.
            # Successful execution alone is not sufficient.
            addresses_problem = evidence_supports_problem

        problem_resolved = (
            check_succeeded
            and addresses_problem
        )

        learnable = problem_resolved

        evaluation = {
            "success": problem_resolved,
            "check_succeeded": check_succeeded,
            "problem_resolved": problem_resolved,
            "learnable": learnable,
            "confidence": (
                "high"
                if problem_resolved
                else "low"
            ),
            "problem_categories": problem_categories,
            "check_type": check_type,
            "conclusion": (
                "Evidence supports resolution of the stated problem."
                if problem_resolved
                else (
                    "Check succeeded, but the evidence does not prove "
                    "the stated problem was resolved."
                )
            ),
            "check_evaluation": check_evaluation,
        }

        self.last_evaluation = evaluation
        return evaluation

    def status(self):
        return {
            "version": self.VERSION,
            "evaluated": self.last_evaluation is not None,
            "last_evaluation": self.last_evaluation,
        }
