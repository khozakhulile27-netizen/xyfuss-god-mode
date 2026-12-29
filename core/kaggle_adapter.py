"""Bounded Kaggle CLI adapter for XYFUSS.

Credentials remain in the local Kaggle CLI credential store/environment.
This adapter never reads, prints, logs, or transmits credential values.
"""
import os
import re
import shutil
import subprocess
from pathlib import Path


class KaggleAdapterError(RuntimeError):
    """Raised when a Kaggle CLI operation cannot be completed safely."""


class KaggleAdapter:
    VERSION = "0.1.0"
    DEFAULT_TIMEOUT_SECONDS = 60
    MAX_TIMEOUT_SECONDS = 600
    KERNEL_REF = re.compile(r"^[A-Za-z0-9_-]+/[A-Za-z0-9_-]+$")

    def __init__(self, executable=None, timeout=DEFAULT_TIMEOUT_SECONDS,
                 run=subprocess.run, environ=None):
        self.executable = executable or shutil.which("kaggle")
        self.timeout = timeout
        self._run = run
        self._environ = os.environ if environ is None else environ

    def _validate_ready(self):
        if not self.executable:
            raise KaggleAdapterError(
                "Kaggle CLI was not found. Install/configure it in the local environment."
            )
        if not isinstance(self.timeout, int) or isinstance(self.timeout, bool):
            raise KaggleAdapterError("Timeout must be an integer.")
        if not 1 <= self.timeout <= self.MAX_TIMEOUT_SECONDS:
            raise KaggleAdapterError("Timeout is outside the permitted range.")

    @classmethod
    def _validate_kernel_ref(cls, kernel_ref):
        if not isinstance(kernel_ref, str) or not cls.KERNEL_REF.fullmatch(kernel_ref):
            raise ValueError("Kernel reference must use owner/slug format.")
        return kernel_ref

    def _execute(self, arguments, cwd=None, timeout=None):
        self._validate_ready()
        command = [self.executable, *arguments]
        try:
            result = self._run(
                command,
                cwd=str(cwd) if cwd is not None else None,
                env=dict(self._environ),
                capture_output=True,
                text=True,
                timeout=timeout or self.timeout,
                shell=False,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise KaggleAdapterError("Kaggle operation timed out.") from error
        except OSError as error:
            raise KaggleAdapterError("Kaggle CLI could not be started.") from error

        if result.returncode != 0:
            # CLI output is intentionally not copied into exception text: it
            # may contain paths or other sensitive diagnostic information.
            raise KaggleAdapterError(
                "Kaggle CLI operation failed (exit code {}).".format(result.returncode)
            )
        return {
            "success": True,
            "returncode": result.returncode,
            "output": (result.stdout or "").strip(),
        }

    def version(self):
        """Return the installed Kaggle CLI version without exposing credentials."""
        return self._execute(["--version"])

    def kernel_status(self, kernel_ref):
        """Read the execution status of a Kaggle notebook/kernel."""
        kernel_ref = self._validate_kernel_ref(kernel_ref)
        result = self._execute(["kernels", "status", kernel_ref])
        return {"kernel": kernel_ref, **result}

    def push_kernel(self, kernel_dir, *, approved=False):
        """Push a local notebook only after the caller explicitly approves it."""
        if approved is not True:
            raise PermissionError("Kaggle kernel push requires explicit approval.")
        if not isinstance(kernel_dir, (str, os.PathLike)):
            raise ValueError("Kernel directory must be a local path.")
        directory = Path(kernel_dir).expanduser()
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError("Kernel directory must be an existing real directory.")
        metadata = directory / "kernel-metadata.json"
        notebook_files = list(directory.glob("*.ipynb"))
        if metadata.is_symlink() or not metadata.is_file() or not notebook_files:
            raise ValueError("Kernel directory needs kernel-metadata.json and an .ipynb file.")
        result = self._execute(["kernels", "push", "-p", str(directory.resolve())],
                               cwd=directory.resolve(), timeout=self.MAX_TIMEOUT_SECONDS)
        return {"directory": str(directory.resolve()), **result}

    def status(self):
        """Report adapter readiness without checking or disclosing credentials."""
        return {
            "version": self.VERSION,
            "cli_available": bool(self.executable),
            "credential_values_read": False,
            "credential_values_logged": False,
            "push_requires_explicit_approval": True,
        }
