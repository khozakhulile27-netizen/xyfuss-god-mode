"""Evidence-conscious first implementation of the XYFUSS Talent Agent."""

from datetime import datetime, timezone


class TalentAgent:
    agent_id = "talent"

    def handle(self, message):
        payload = message.get("payload", {})
        if not isinstance(payload, dict):
            raise ValueError("payload must be a dictionary.")

        experience = payload.get("experience_context")
        if not isinstance(experience, dict):
            raise ValueError("experience_context must be a dictionary.")

        reported_skills = experience.get("reported_skills", [])
        if not isinstance(reported_skills, list) or any(
            not isinstance(item, str) or not item.strip()
            for item in reported_skills
        ):
            raise ValueError("reported_skills must be a list of non-empty strings.")

        evidence_items = experience.get("evidence", [])
        if not isinstance(evidence_items, list) or any(
            not isinstance(item, str) or not item.strip()
            for item in evidence_items
        ):
            raise ValueError("evidence must be a list of non-empty strings.")

        skills = [
            {
                "skill": skill.strip(),
                "evidence_status": "user_reported",
                "evidence": list(evidence_items),
            }
            for skill in reported_skills
        ]

        limitations = [
            "Skills are based only on information supplied in this task.",
            "No independent practical assessment or credential verification was performed.",
        ]
        if not reported_skills:
            limitations.insert(
                0,
                "No skills were supplied; the agent cannot infer skills from missing information.",
            )

        return {
            "task_id": message["task_id"],
            "agent_id": self.agent_id,
            "status": "completed" if reported_skills else "needs_input",
            "summary": (
                f"Recorded {len(skills)} user-reported skill(s)."
                if skills
                else "No skills were supplied for assessment."
            ),
            "findings": skills,
            "limitations": limitations,
            "risk_flags": [],
            "recommended_next_step": (
                "Choose one reported skill for a learning or work-readiness plan."
                if skills
                else "Provide practical experience or skills you want assessed."
            ),
            "requires_human_approval": False,
            "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
