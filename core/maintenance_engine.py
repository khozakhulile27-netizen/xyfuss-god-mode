from datetime import datetime


class MaintenanceEngine:

    VALID_ACTIONS = {
        "inspect",
        "scan",
        "diagnose",
        "repair",
        "verify",
        "report",
    }

    def __init__(
        self,
        registry=None,
        event_bus=None,
        audit_log=None,
        stability_manager=None,
    ):
        self.registry = registry
        self.event_bus = event_bus
        self.audit_log = audit_log
        self.stability_manager = stability_manager

        self.targets = {}

    # -------------------------------------------------
    # REGISTER TARGET
    # -------------------------------------------------

    def register_target(
        self,
        name,
        target_type="general",
        description="",
        actions=None,
        handler=None,
        metadata=None,
    ):

        name = str(name).strip()

        if not name:
            raise ValueError(
                "Maintenance target name is required."
            )

        actions = (
            actions
            if isinstance(actions, list)
            else []
        )

        invalid_actions = [
            action
            for action in actions
            if action not in self.VALID_ACTIONS
        ]

        if invalid_actions:
            raise ValueError(
                "Unsupported maintenance actions: "
                + ", ".join(invalid_actions)
            )

        self.targets[name] = {
            "name": name,
            "target_type": str(
                target_type
            ).strip().lower(),
            "description": str(
                description
            ).strip(),
            "actions": actions,
            "handler": handler,
            "metadata": (
                metadata
                if isinstance(metadata, dict)
                else {}
            ),
            "registered": datetime.now().isoformat(),
        }

        return self.targets[name]

    # -------------------------------------------------
    # REMOVE TARGET
    # -------------------------------------------------

    def unregister_target(
        self,
        name
    ):

        return (
            self.targets.pop(
                name,
                None
            )
            is not None
        )

    # -------------------------------------------------
    # GET TARGET
    # -------------------------------------------------

    def get_target(
        self,
        name
    ):

        return self.targets.get(
            name
        )

    # -------------------------------------------------
    # LIST TARGETS
    # -------------------------------------------------

    def list_targets(
        self,
        target_type=None
    ):

        targets = list(
            self.targets.values()
        )

        if target_type is not None:

            target_type = (
                str(target_type)
                .strip()
                .lower()
            )

            targets = [
                target
                for target in targets
                if target.get(
                    "target_type"
                ) == target_type
            ]

        return sorted(
            targets,
            key=lambda target: target.get(
                "name",
                ""
            )
        )

    # -------------------------------------------------
    # FIND TARGETS BY ACTION
    # -------------------------------------------------

    def find_by_action(
        self,
        action
    ):

        action = str(
            action
        ).strip().lower()

        return [
            target
            for target in self.targets.values()
            if action in target.get(
                "actions",
                []
            )
        ]

    # -------------------------------------------------
    # RUN MAINTENANCE
    # -------------------------------------------------

    def run(
        self,
        target_name,
        action="inspect",
        context=None,
    ):

        action = str(
            action
        ).strip().lower()

        if action not in self.VALID_ACTIONS:

            return {
                "success": False,
                "target": target_name,
                "action": action,
                "error": "Unsupported maintenance action.",
            }

        target = self.get_target(
            target_name
        )

        if target is None:

            return {
                "success": False,
                "target": target_name,
                "action": action,
                "error": "Maintenance target not found.",
            }

        if action not in target.get(
            "actions",
            []
        ):

            return {
                "success": False,
                "target": target_name,
                "action": action,
                "error": (
                    "Target does not support this "
                    "maintenance action."
                ),
            }

        started = datetime.now().isoformat()

        try:

            handler = target.get(
                "handler"
            )

            if handler is None:

                result = {
                    "status": "registered_only",
                    "message": (
                        "Target is registered, "
                        "but has no execution handler."
                    ),
                }

            else:

                result = handler(
                    action=action,
                    context=context,
                )

            report = {
                "success": True,
                "target": target_name,
                "target_type": target.get(
                    "target_type"
                ),
                "action": action,
                "started": started,
                "completed": datetime.now().isoformat(),
                "result": result,
                "context": context,
            }

            self._record_event(
                "maintenance_completed",
                report
            )

            return report

        except Exception as error:

            report = {
                "success": False,
                "target": target_name,
                "target_type": target.get(
                    "target_type"
                ),
                "action": action,
                "started": started,
                "completed": datetime.now().isoformat(),
                "error": str(error),
                "context": context,
            }

            self._record_event(
                "maintenance_failed",
                report
            )

            if self.stability_manager is not None:

                self.stability_manager.record_error(
                    f"maintenance:{target_name}",
                    error,
                    context
                )

            return report

    # -------------------------------------------------
    # INSPECT TARGET
    # -------------------------------------------------

    def inspect(
        self,
        target_name,
        context=None
    ):

        return self.run(
            target_name,
            action="inspect",
            context=context,
        )

    # -------------------------------------------------
    # SCAN TARGET
    # -------------------------------------------------

    def scan(
        self,
        target_name,
        context=None
    ):

        return self.run(
            target_name,
            action="scan",
            context=context,
        )

    # -------------------------------------------------
    # DIAGNOSE TARGET
    # -------------------------------------------------

    def diagnose(
        self,
        target_name,
        context=None
    ):

        return self.run(
            target_name,
            action="diagnose",
            context=context,
        )

    # -------------------------------------------------
    # REPAIR TARGET
    # -------------------------------------------------

    def repair(
        self,
        target_name,
        context=None
    ):

        return self.run(
            target_name,
            action="repair",
            context=context,
        )

    # -------------------------------------------------
    # VERIFY TARGET
    # -------------------------------------------------

    def verify(
        self,
        target_name,
        context=None
    ):

        return self.run(
            target_name,
            action="verify",
            context=context,
        )

    # -------------------------------------------------
    # REPORT TARGET
    # -------------------------------------------------

    def report(
        self,
        target_name,
        context=None
    ):

        return self.run(
            target_name,
            action="report",
            context=context,
        )

    # -------------------------------------------------
    # EVENT/AUDIT
    # -------------------------------------------------

    def _record_event(
        self,
        event_name,
        data
    ):

        if self.event_bus is not None:

            try:

                self.event_bus.publish(
                    event_name,
                    data
                )

            except Exception:
                pass

        if self.audit_log is not None:

            try:

                self.audit_log.record(
                    event_name,
                    "maintenance",
                    data
                )

            except Exception:
                pass

    # -------------------------------------------------
    # SHOW
    # -------------------------------------------------

    def show_targets(self):

        print(
            "\n===== XYFUSS MAINTENANCE TARGETS ====="
        )

        targets = self.list_targets()

        if not targets:

            print(
                "No maintenance targets registered."
            )

            return

        for target in targets:

            print(
                f"\n✓ {target['name']}"
            )

            print(
                "  Type:",
                target.get(
                    "target_type",
                    "general"
                )
            )

            print(
                "  Description:",
                target.get(
                    "description",
                    ""
                )
            )

            actions = target.get(
                "actions",
                []
            )

            print(
                "  Actions:",
                ", ".join(actions)
            )

    # -------------------------------------------------
    # TARGET REPORT
    # -------------------------------------------------

    def show_result(
        self,
        result
    ):

        print(
            "\n===== MAINTENANCE RESULT ====="
        )

        print(
            "Target:",
            result.get(
                "target",
                ""
            )
        )

        print(
            "Action:",
            result.get(
                "action",
                ""
            )
        )

        print(
            "Success:",
            result.get(
                "success",
                False
            )
        )

        if result.get("error"):

            print(
                "Error:",
                result["error"]
            )

        if result.get("result"):

            print(
                "Result:",
                result["result"]
            )
