"""
=========================================================
XYFUSS EXECUTION ENGINE
=========================================================

Purpose
-------
Execute controlled project commands and capture evidence.

Design principle
----------------
Execute deliberately.
Capture everything.
Use timeouts.
Never hide failures.
Never claim success without evidence.

The first version is intentionally conservative.
"""

import os
import subprocess
from datetime import datetime
from pathlib import Path


class ExecutionEngine:

    def __init__(
        self,
        project_path=".",
        default_timeout=120,
    ):
        self.project_path = os.path.abspath(
            project_path
        )
        self.default_timeout = int(
            default_timeout
        )
        self.last_execution = None

    # =================================================
    # COMMAND EXECUTION
    # =================================================

    def run(
        self,
        command,
        timeout=None,
        cwd=None,
    ):
        """
        Execute a controlled command and return structured
        evidence.

        Shell execution is disabled deliberately.
        Commands must therefore be supplied as a list.
        """

        if not isinstance(command, (list, tuple)):
            raise TypeError(
                "command must be a list or tuple."
            )

        if not command:
            raise ValueError(
                "command cannot be empty."
            )

        command = [
            str(item)
            for item in command
        ]

        working_directory = os.path.abspath(
            cwd or self.project_path
        )

        if not os.path.isdir(
            working_directory
        ):
            raise ValueError(
                "Working directory does not exist: "
                + working_directory
            )

        timeout = (
            self.default_timeout
            if timeout is None
            else int(timeout)
        )

        started = datetime.now()

        try:
            completed = subprocess.run(
                command,
                cwd=working_directory,
                capture_output=True,
                text=True,
                timeout=timeout,
                shell=False,
                check=False,
            )

            finished = datetime.now()

            result = {
                "command": command,
                "cwd": working_directory,
                "started": started.isoformat(),
                "finished": finished.isoformat(),
                "return_code": completed.returncode,
                "success": (
                    completed.returncode == 0
                ),
                "stdout": completed.stdout,
                "stderr": completed.stderr,
                "timed_out": False,
            }

        except subprocess.TimeoutExpired as error:

            finished = datetime.now()

            result = {
                "command": command,
                "cwd": working_directory,
                "started": started.isoformat(),
                "finished": finished.isoformat(),
                "return_code": None,
                "success": False,
                "stdout": (
                    error.stdout
                    if error.stdout
                    else ""
                ),
                "stderr": (
                    error.stderr
                    if error.stderr
                    else ""
                ),
                "timed_out": True,
                "timeout": timeout,
            }

        except OSError as error:

            finished = datetime.now()

            result = {
                "command": command,
                "cwd": working_directory,
                "started": started.isoformat(),
                "finished": finished.isoformat(),
                "return_code": None,
                "success": False,
                "stdout": "",
                "stderr": str(error),
                "timed_out": False,
                "execution_error": str(error),
            }

        self.last_execution = result

        return result

    # =================================================
    # PYTHON COMPILE
    # =================================================

    def compile_python(
        self,
        file_path,
    ):
        """
        Compile a Python file without executing it.
        """

        return self.run(
            [
                "python",
                "-m",
                "py_compile",
                str(file_path),
            ]
        )

    # =================================================
    # PYTHON IMPORT
    # =================================================

    def python_import(
        self,
        module_name,
    ):
        """
        Test whether a Python module can be imported.

        The import is executed in a separate Python process and
        produces structured execution evidence.
        """

        module_name = str(
            module_name
        ).strip()

        if not module_name:
            raise ValueError(
                "module_name is required."
            )

        return self.run(
            [
                "python",
                "-c",
                (
                    "import "
                    + module_name
                ),
            ]
        )

    # =================================================
    # TEST COMMAND
    # =================================================

    def run_tests(
        self,
        test_path=None,
        timeout=None,
    ):
        """
        Run the project's Python unittest discovery.

        Pytest is intentionally not assumed to be installed.
        """

        command = [
            "python",
            "-m",
            "unittest",
        ]

        if test_path:
            path = Path(test_path)

            if path.is_file():
                command.append(str(test_path))
            else:
                command.extend(
                    [
                        "discover",
                        "-s",
                        str(test_path),
                    ]
                )
        else:
            command.append("discover")

        return self.run(
            command,
            timeout=timeout,
        )

    # =================================================
    # EVIDENCE
    # =================================================

    def evidence(self):
        """
        Return the most recent execution evidence.
        """

        if self.last_execution is None:
            return {
                "available": False,
                "execution": None,
            }

        return {
            "available": True,
            "execution": self.last_execution,
        }

    # =================================================
    # STATUS
    # =================================================

    def status(self):
        return {
            "project_path": self.project_path,
            "default_timeout": self.default_timeout,
            "executed": (
                self.last_execution is not None
            ),
            "last_success": (
                self.last_execution.get(
                    "success"
                )
                if self.last_execution
                else None
            ),
            "last_return_code": (
                self.last_execution.get(
                    "return_code"
                )
                if self.last_execution
                else None
            ),
            "last_timed_out": (
                self.last_execution.get(
                    "timed_out"
                )
                if self.last_execution
                else None
            ),
        }
