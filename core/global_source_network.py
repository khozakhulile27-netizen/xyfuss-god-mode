from datetime import datetime


class GlobalSourceNetwork:
    """
    Global source network for Xyfuss.

    Maintains a structured registry of public source families.
    This layer does not collect or trust information.

    Its purpose is to help Xyfuss determine where useful
    information may be discovered for a particular objective.
    """

    VERSION = 1

    def __init__(self):
        self.source_families = []
        self.last_family = None

    def register_family(
        self,
        name,
        source_types,
        capabilities,
        description="",
        public=True,
    ):
        name = str(name).strip()

        if not name:
            raise ValueError("Source family name is required.")

        if not isinstance(source_types, (list, tuple)):
            raise TypeError(
                "source_types must be a list or tuple."
            )

        if not isinstance(capabilities, (list, tuple)):
            raise TypeError(
                "capabilities must be a list or tuple."
            )

        family = {
            "name": name,
            "source_types": [
                str(item).strip()
                for item in source_types
                if str(item).strip()
            ],
            "capabilities": [
                str(item).strip()
                for item in capabilities
                if str(item).strip()
            ],
            "description": str(description).strip(),
            "public": bool(public),
            "registered_at": datetime.now().isoformat(),
        }

        existing = next(
            (
                item
                for item in self.source_families
                if item["name"].lower() == name.lower()
            ),
            None,
        )

        if existing is not None:
            return existing

        self.source_families.append(family)
        self.last_family = family

        return family

    def register_default_network(self):
        """
        Register the initial public knowledge network.

        These are source families, not individual websites.
        """

        defaults = [
            {
                "name": "Official Documentation",
                "source_types": [
                    "documentation",
                    "official_docs",
                ],
                "capabilities": [
                    "software_engineering",
                    "api_knowledge",
                    "technical_reference",
                ],
                "description": (
                    "Official technical documentation and "
                    "reference material."
                ),
            },
            {
                "name": "Open Source Ecosystem",
                "source_types": [
                    "open_source",
                    "repositories",
                ],
                "capabilities": [
                    "software_engineering",
                    "implementation_patterns",
                    "dependency_management",
                ],
                "description": (
                    "Public software repositories and "
                    "open-source implementations."
                ),
            },
            {
                "name": "Research and Publications",
                "source_types": [
                    "research",
                    "publication",
                ],
                "capabilities": [
                    "artificial_intelligence",
                    "science",
                    "algorithms",
                    "emerging_technology",
                ],
                "description": (
                    "Public research, papers, technical studies, "
                    "and scientific publications."
                ),
            },
            {
                "name": "Developer Communities",
                "source_types": [
                    "community",
                    "discussion",
                ],
                "capabilities": [
                    "troubleshooting",
                    "software_engineering",
                    "practical_knowledge",
                ],
                "description": (
                    "Public technical discussions and "
                    "developer problem-solving knowledge."
                ),
            },
            {
                "name": "Public Web Knowledge",
                "source_types": [
                    "web",
                    "public_web",
                ],
                "capabilities": [
                    "general_knowledge",
                    "current_information",
                    "discovery",
                ],
                "description": (
                    "Publicly accessible web information "
                    "for broad discovery."
                ),
            },
            {
                "name": "Standards and Specifications",
                "source_types": [
                    "standard",
                    "specification",
                ],
                "capabilities": [
                    "interoperability",
                    "security",
                    "software_engineering",
                    "technical_reference",
                ],
                "description": (
                    "Public standards, specifications, and "
                    "technical interoperability references."
                ),
            },
            {
                "name": "Public Datasets",
                "source_types": [
                    "dataset",
                    "data",
                ],
                "capabilities": [
                    "data_analysis",
                    "machine_learning",
                    "pattern_discovery",
                ],
                "description": (
                    "Publicly available datasets useful for "
                    "analysis and experimentation."
                ),
            },
            {
                "name": "Educational Resources",
                "source_types": [
                    "education",
                    "tutorial",
                ],
                "capabilities": [
                    "learning",
                    "software_engineering",
                    "technical_training",
                ],
                "description": (
                    "Public educational material, tutorials, "
                    "and instructional resources."
                ),
            },
        ]

        registered = []

        for item in defaults:
            registered.append(
                self.register_family(**item)
            )

        return registered

    def list_families(self):
        return list(self.source_families)

    def find_for_capability(self, capability):
        """
        Find source families relevant to a capability.
        """

        capability = str(capability).strip().lower()

        if not capability:
            return []

        matches = []

        for family in self.source_families:
            capabilities = {
                item.lower()
                for item in family.get(
                    "capabilities",
                    [],
                )
            }

            if capability in capabilities:
                matches.append(family)

        return matches

    def find_for_source_type(self, source_type):
        """
        Find source families supporting a source type.
        """

        source_type = str(source_type).strip().lower()

        if not source_type:
            return []

        return [
            family
            for family in self.source_families
            if source_type in {
                item.lower()
                for item in family.get(
                    "source_types",
                    [],
                )
            }
        ]

    def status(self):
        return {
            "version": self.VERSION,
            "families": len(self.source_families),
            "has_last_family": self.last_family is not None,
        }
