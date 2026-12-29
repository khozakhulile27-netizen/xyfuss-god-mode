# XECC Project Adapter Contract

This document defines the interface future adapters must implement. It is a contract, not a claim that GitHub, Kaggle, or cloud execution adapters are already implemented.

## Required adapter metadata

Each adapter declares:
- stable adapter ID and version
- supported operation names
- required permission tier for each operation
- input schema and output schema
- timeout and output-size limits
- whether an operation mutates remote or local state
- verification method
- secret requirements (names only; never secret values)

## Operation rules

- Operations are named and typed; never accept arbitrary shell strings.
- Validate all arguments before execution.
- Resolve project paths through the registered project workspace.
- Enforce timeout, cancellation, and bounded output.
- Redact secrets from stdout, stderr, exceptions, and audit payloads.
- Return structured status: `success`, `failed`, or `needs_approval`.
- Include evidence references for verification.
- Mutating operations create a checkpoint before execution.
- High-impact actions require explicit, scoped approval.

## Suggested operation shape

```python
class ProjectAdapter:
    adapter_id: str
    version: str

    def capabilities(self) -> dict:
        """Return operation schemas and permission requirements."""

    def inspect(self, project_id: str, request: dict) -> dict:
        """Read-only inspection."""

    def validate(self, project_id: str, request: dict) -> dict:
        """Run bounded, allowlisted validation."""

    def prepare(self, project_id: str, request: dict) -> dict:
        """Prepare a change without publishing it."""

    def publish(self, project_id: str, request: dict, approval: dict) -> dict:
        """Perform an explicitly approved external mutation."""
```

The interface above is illustrative. Implementation must follow the repository's existing service conventions and dependency-injection patterns after codebase inspection.
