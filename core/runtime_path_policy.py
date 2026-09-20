from pathlib import Path


class RuntimePathPolicy:
    """
    Validate filesystem paths for bounded runtime work.

    This policy does not execute, read, write, or delete files.
    It only resolves paths and verifies that they remain inside
    the configured runtime workspace.
    """

    VERSION = "1.0"

    def __init__(self, workspace_path="data/runtime_workspace"):
        self.workspace_path = Path(workspace_path).resolve()

    def resolve(self, path):
        if not path:
            raise ValueError("Runtime path is required.")

        return Path(path).resolve()

    def is_allowed(self, path):
        try:
            resolved = self.resolve(path)
            resolved.relative_to(self.workspace_path)
            return True
        except (ValueError, TypeError):
            return False

    def validate(self, path, role="path"):
        resolved = self.resolve(path)

        try:
            resolved.relative_to(self.workspace_path)
        except ValueError as error:
            raise ValueError(
                f"Runtime {role} must remain inside the runtime workspace."
            ) from error

        return str(resolved)

    def workspace(self):
        return str(self.workspace_path)
