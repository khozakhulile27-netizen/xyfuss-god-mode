"""Practical first implementation of the XYFUSS Education Agent."""

from datetime import datetime, timezone


class EducationAgent:
    agent_id = "education"

    def handle(self, message):
        payload = message.get("payload", {})
        if not isinstance(payload, dict):
            raise ValueError("payload must be a dictionary.")

        learning_goal = payload.get("learning_goal")
        if not isinstance(learning_goal, str) or not learning_goal.strip():
            raise ValueError("learning_goal must be a non-empty string.")

        goal = learning_goal.strip()
        pathway = [
            {
                "stage": 1,
                "title": "Understand the foundations",
                "activities": [
                    f"Write down what you already know about {goal}.",
                    "Learn the key terms, concepts, and basic principles.",
                ],
            },
            {
                "stage": 2,
                "title": "Study reliable learning material",
                "activities": [
                    "Use beginner-friendly lessons from reputable providers.",
                    "Take notes and list questions that need clarification.",
                ],
            },
            {
                "stage": 3,
                "title": "Practise safely",
                "activities": [
                    "Complete beginner exercises or simulations.",
                    "Use supervision and appropriate safety guidance for practical or regulated activities.",
                ],
            },
            {
                "stage": 4,
                "title": "Check progress",
                "activities": [
                    "Complete a small project or knowledge check.",
                    "Ask a qualified person or instructor to review practical work where appropriate.",
                ],
            },
        ]

        return {
            "task_id": message["task_id"],
            "agent_id": self.agent_id,
            "status": "completed",
            "summary": f"Created a beginner learning pathway for: {goal}.",
            "findings": [
                {
                    "learning_goal": goal,
                    "pathway": pathway,
                    "evidence_status": "general_guidance",
                }
            ],
            "limitations": [
                "This is a general beginner pathway, not an accredited curriculum.",
                "Specific requirements, qualifications, and safety rules depend on the subject and location.",
            ],
            "risk_flags": [],
            "recommended_next_step": "Choose a first lesson and set a realistic practice schedule.",
            "requires_human_approval": False,
            "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
