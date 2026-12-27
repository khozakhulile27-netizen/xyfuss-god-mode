"""Static, repeatable checks for XYFUSS-generated starter web projects.

Checks inspect files and parse markup; they do not execute project code.
"""
import hashlib
from html.parser import HTMLParser
from pathlib import Path


class _MarkupInspector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.ids = set()
        self.links = set()
        self.scripts = set()
        self.title_depth = 0
        self.title_text = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append(tag)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "link" and attrs.get("href"):
            self.links.add(attrs["href"])
        if tag == "script" and attrs.get("src"):
            self.scripts.add(attrs["src"])
        if tag == "title":
            self.title_depth += 1

    def handle_endtag(self, tag):
        if tag == "title" and self.title_depth:
            self.title_depth -= 1

    def handle_data(self, data):
        if self.title_depth:
            self.title_text.append(data)


class ProjectVerificationEngine:
    VERSION = "0.1.0"
    REQUIRED_WEB_FILES = ("index.html", "styles.css", "app.js", "README.md")

    def __init__(self, workspace_manager, audit_log=None):
        if workspace_manager is None:
            raise ValueError("A project workspace manager is required.")
        self.workspace_manager = workspace_manager
        self.audit_log = audit_log

    def _workspace(self, project_id, customer_id):
        project = self.workspace_manager.get_project(project_id, customer_id=customer_id)
        if project is None:
            return None
        root = Path(project["workspace_path"])
        if root.is_symlink() or not root.is_dir():
            return None
        root = root.resolve()
        try:
            root.relative_to(self.workspace_manager.root_path.resolve())
        except ValueError:
            return None
        return root

    def verify_web_scaffold(self, project_id, customer_id):
        root = self._workspace(project_id, customer_id)
        if root is None:
            return None
        checks = []
        evidence = {}

        def record(name, passed, detail):
            checks.append({"name": name, "status": "passed" if passed else "failed", "detail": detail})

        files = {}
        for relative in self.REQUIRED_WEB_FILES:
            path = root / relative
            safe = not path.is_symlink() and path.is_file()
            record("file:" + relative, safe, "Regular project file exists." if safe else "Required file is missing or unsafe.")
            if safe:
                data = path.read_bytes()
                files[relative] = data
                evidence[relative] = hashlib.sha256(data).hexdigest()

        if "index.html" in files:
            parser = _MarkupInspector()
            try:
                parser.feed(files["index.html"].decode("utf-8"))
                parser.close()
                markup_ok = (
                    "html" in parser.tags
                    and "main" in parser.tags
                    and "form" in parser.tags
                    and bool(parser.title_text)
                    and "styles.css" in parser.links
                    and "app.js" in parser.scripts
                    and {"item-form", "item-input", "item-list"}.issubset(parser.ids)
                )
                detail = "Markup parsed; expected page structure and asset references found."
            except (UnicodeDecodeError, Exception) as error:
                markup_ok = False
                detail = "Markup inspection failed: " + type(error).__name__
            record("html_structure", markup_ok, detail)

        if "app.js" in files:
            try:
                source = files["app.js"].decode("utf-8")
                js_ok = (
                    "addEventListener" in source
                    and "textContent" in source
                    and "eval(" not in source
                    and "new Function(" not in source
                )
                detail = "Expected client interaction markers found; JavaScript was not executed."
            except UnicodeDecodeError:
                js_ok = False
                detail = "JavaScript file is not valid UTF-8."
            record("javascript_static_review", js_ok, detail)

        if "styles.css" in files:
            try:
                css = files["styles.css"].decode("utf-8")
                css_ok = "box-sizing" in css and "@media" in css and "body" in css
                detail = "Responsive stylesheet markers found; CSS was not rendered."
            except UnicodeDecodeError:
                css_ok = False
                detail = "Stylesheet is not valid UTF-8."
            record("stylesheet_static_review", css_ok, detail)

        if "README.md" in files:
            try:
                readme = files["README.md"].decode("utf-8")
                readme_ok = "python -m http.server 8000" in readme and "production-ready" in readme
                detail = "Local run instructions and scope limitations are documented."
            except UnicodeDecodeError:
                readme_ok = False
                detail = "README is not valid UTF-8."
            record("documentation", readme_ok, detail)

        passed = sum(1 for check in checks if check["status"] == "passed")
        failed = len(checks) - passed
        report = {
            "verification_version": self.VERSION,
            "project_id": project_id,
            "status": "STATIC_CHECKS_PASSED" if failed == 0 else "STATIC_CHECKS_FAILED",
            "checks_passed": passed,
            "checks_failed": failed,
            "checks": checks,
            "file_sha256": evidence,
            "execution_performed": False,
            "limitations": [
                "No application code was executed.",
                "No browser rendering or interaction test was performed.",
                "No security, accessibility, backend, database, or deployment test is implied.",
            ],
        }
        if self.audit_log is not None:
            self.audit_log.record(
                "User project static verification completed",
                category="project_verification",
                data={"project_id": project_id, "customer_id": customer_id,
                      "status": report["status"], "checks_passed": passed,
                      "checks_failed": failed},
            )
        return report

    def status(self):
        return {
            "available": True,
            "version": self.VERSION,
            "performs_static_checks": True,
            "executes_project_code": False,
            "browser_tests": False,
        }
