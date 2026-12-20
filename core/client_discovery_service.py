"""Public, read-only discovery of services Xyfuss can currently offer."""
import re


class ClientDiscoveryService:
    """Search only approved public descriptions; never expose internal executors."""

    def __init__(self, work_service_registry, capability_registry):
        self.work_services = work_service_registry
        self.capabilities = capability_registry

    @staticmethod
    def _tokens(value):
        return set(re.findall(r"[a-z0-9]{2,}", str(value or "").lower()))

    def categories(self):
        values = set()
        for item in self.work_services.list():
            if str(item.get("status", "available")).lower() == "available":
                category = str(item.get("category", "general")).strip().lower()
                if category:
                    values.add(category)
        for item in self.capabilities.list():
            if str(item.get("status", "available")).lower() == "available":
                category = str(item.get("category", "general")).strip().lower()
                if category:
                    values.add(category)
        return sorted(values)

    def search(self, query, category=None, limit=12):
        if not isinstance(query, str) or not query.strip():
            raise ValueError("A search phrase is required.")
        if len(query) > 240:
            raise ValueError("Search phrase is too long.")
        if category is not None and (not isinstance(category, str) or len(category) > 80):
            raise ValueError("Invalid category.")
        if not isinstance(limit, int) or limit < 1 or limit > 20:
            raise ValueError("Limit must be between 1 and 20.")

        terms = self._tokens(query)
        requested_category = category.strip().lower() if category else None
        results = []
        seen = set()

        for item in self.work_services.list():
            if str(item.get("status", "available")).lower() != "available":
                continue
            item_category = str(item.get("category", "general")).strip().lower()
            if requested_category and item_category != requested_category:
                continue
            name = str(item.get("name", ""))
            description = str(item.get("description", ""))
            searchable = self._tokens(" ".join([
                name, item_category, description, item.get("capability", ""),
                " ".join(item.get("matching_skills", []) if isinstance(item.get("matching_skills"), list) else []),
                " ".join(item.get("deliverables", []) if isinstance(item.get("deliverables"), list) else []),
            ]))
            overlap = terms.intersection(searchable)
            score = len(overlap) / max(len(terms), 1)
            if score <= 0:
                continue
            results.append({
                "id": "service:" + name,
                "name": name.replace("_", " ").title(),
                "category": item_category,
                "description": description[:500],
                "match_score": round(score, 3),
                "source": "registered_work_service",
                "availability": "listed_as_available",
                "next_step": "Submit a help request so Xyfuss can confirm requirements and availability.",
            })
            seen.add(name)

        for item in self.capabilities.list():
            if str(item.get("status", "available")).lower() != "available":
                continue
            item_category = str(item.get("category", "general")).strip().lower()
            if requested_category and item_category != requested_category:
                continue
            name = str(item.get("name", ""))
            description = str(item.get("description", ""))
            abilities = item.get("capabilities", []) if isinstance(item.get("capabilities"), list) else []
            searchable = self._tokens(" ".join([name, item_category, description, " ".join(abilities)]))
            overlap = terms.intersection(searchable)
            score = len(overlap) / max(len(terms), 1)
            if score <= 0 or name in seen:
                continue
            results.append({
                "id": "capability:" + name,
                "name": name.replace("_", " ").title(),
                "category": item_category,
                "description": description[:500],
                "match_score": round(score, 3),
                "source": "registered_capability",
                "availability": "catalogued_not_execution_verified",
                "next_step": "Ask Xyfuss to confirm whether this capability is ready for your request.",
            })

        results.sort(key=lambda item: (-item["match_score"], item["name"]))
        return {
            "query": query.strip(),
            "category": requested_category,
            "result_count": min(len(results), limit),
            "results": results[:limit],
            "catalogue_categories": self.categories(),
            "limitations": [
                "Search covers Xyfuss's registered public service and capability catalogue only.",
                "A catalogue entry is not proof that work is available, completed, or guaranteed.",
                "No owner controls, internal executors, private records, or other clients' data are exposed.",
            ],
        }
