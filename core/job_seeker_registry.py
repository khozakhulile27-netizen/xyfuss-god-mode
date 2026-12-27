"""Privacy-conscious job-seeker and application tracking foundation.

This module records candidate consent, job applications and evidence-backed
placements. It does not scrape job boards, submit applications, contact
employers, or process money. Those actions require separate integrations and
explicit authorization.
"""
import json
import copy
import math
import os
import tempfile
import uuid
from datetime import datetime, timezone


class JobSeekerRegistry:
    VERSION = "1.0"
    APPLICATION_STATUSES = {
        "discovered", "saved", "approved", "submitted", "interview",
        "offer", "hired", "rejected", "withdrawn",
    }

    def __init__(self, file_path="data/employment_network.json", audit_log=None):
        self.file_path = file_path
        self.audit_log = audit_log
        self.job_seekers = {}
        self.applications = {}
        self.placements = {}
        self.load_error = None
        self.load()

    @staticmethod
    def _text(value, field, required=False, limit=500):
        value = str(value or "").strip()
        if required and not value:
            raise ValueError(f"{field} is required.")
        if len(value) > limit:
            raise ValueError(f"{field} exceeds {limit} characters.")
        return value

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _id(prefix):
        return f"{prefix}-{uuid.uuid4().hex[:12].upper()}"

    def load(self):
        self.load_error = None
        if not os.path.exists(self.file_path):
            return
        try:
            with open(self.file_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if not isinstance(data, dict):
                raise ValueError("Employment network data must be a JSON object.")
            for key in ("job_seekers", "applications", "placements"):
                if not isinstance(data.get(key, {}), dict):
                    raise ValueError(f"Employment network {key} must be an object.")
            self.job_seekers = data.get("job_seekers", {})
            self.applications = data.get("applications", {})
            self.placements = data.get("placements", {})
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            self.job_seekers, self.applications, self.placements = {}, {}, {}
            self.load_error = exc

    def save(self):
        if self.load_error is not None:
            raise RuntimeError(
                "Employment data could not be loaded safely; refusing to overwrite it."
            ) from self.load_error
        folder = os.path.dirname(self.file_path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        descriptor, temporary_path = tempfile.mkstemp(
            dir=folder or ".", prefix=".employment_network_", suffix=".tmp"
        )
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                json.dump({
                    "version": self.VERSION,
                    "job_seekers": self.job_seekers,
                    "applications": self.applications,
                    "placements": self.placements,
                }, handle, indent=2, ensure_ascii=False)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary_path, self.file_path)
        except Exception:
            try:
                os.close(descriptor)
            except OSError:
                pass
            try:
                os.remove(temporary_path)
            except OSError:
                pass
            raise

    def _record(self, event, data):
        if self.audit_log is not None:
            self.audit_log.record(event, category="employment_network", data=data)

    def register_job_seeker(
        self, name, email, location, skills, job_types,
        consent_to_data_processing=False,
    ):
        if consent_to_data_processing is not True:
            raise ValueError("Explicit job-seeker data-processing consent is required.")
        name = self._text(name, "Name", required=True, limit=120)
        email = self._text(email, "Email", required=True, limit=254)
        if "@" not in email or email.startswith("@") or email.endswith("@"):
            raise ValueError("A valid email address is required.")
        location = self._text(location, "Location", required=True, limit=160)
        if not isinstance(skills, (list, tuple)) or not isinstance(job_types, (list, tuple)):
            raise ValueError("Skills and job types must be lists.")
        clean_skills = sorted({self._text(v, "Skill", required=True, limit=80).lower()
                               for v in skills})
        clean_job_types = sorted({self._text(v, "Job type", required=True, limit=80)
                                  for v in job_types})
        if not clean_skills or not clean_job_types:
            raise ValueError("At least one skill and job type are required.")
        seeker_id = self._id("JS")
        record = {
            "job_seeker_id": seeker_id, "name": name, "email": email,
            "location": location, "skills": clean_skills,
            "job_types": clean_job_types, "consent_to_data_processing": True,
            "consent_recorded_at": self._now(), "status": "active",
            "created_at": self._now(),
        }
        self.job_seekers[seeker_id] = record
        try:
            self.save()
            self._record("job_seeker_registered", {"job_seeker_id": seeker_id})
        except Exception:
            self.job_seekers.pop(seeker_id, None)
            raise
        return dict(record)

    def get_job_seeker(self, job_seeker_id):
        record = self.job_seekers.get(str(job_seeker_id))
        return dict(record) if record else None

    def list_job_seekers(self):
        return [dict(item) for item in self.job_seekers.values()]

    def withdraw_consent(self, job_seeker_id):
        record = self.job_seekers.get(str(job_seeker_id))
        if record is None:
            raise ValueError("Job seeker was not found.")
        previous = dict(record)
        record["consent_to_data_processing"] = False
        record["status"] = "consent_withdrawn"
        record["consent_withdrawn_at"] = self._now()
        try:
            self.save()
            self._record("job_seeker_consent_withdrawn", {"job_seeker_id": job_seeker_id})
        except Exception:
            self.job_seekers[job_seeker_id] = previous
            raise
        return dict(record)

    def add_application(
        self, job_seeker_id, vacancy_id, employer, role,
        vacancy_url="",
    ):
        seeker = self.job_seekers.get(str(job_seeker_id))
        if seeker is None or seeker.get("status") != "active" or not seeker.get("consent_to_data_processing"):
            raise ValueError("An active, consenting job seeker is required.")
        vacancy_id = self._text(vacancy_id, "Vacancy ID", required=True, limit=200)
        employer = self._text(employer, "Employer", required=True, limit=200)
        role = self._text(role, "Role", required=True, limit=200)
        vacancy_url = self._text(vacancy_url, "Vacancy URL", limit=1000)
        duplicate = next((a for a in self.applications.values()
                          if a["job_seeker_id"] == job_seeker_id
                          and a["vacancy_id"] == vacancy_id), None)
        if duplicate:
            return dict(duplicate)
        application_id = self._id("APP")
        record = {
            "application_id": application_id, "job_seeker_id": job_seeker_id,
            "vacancy_id": vacancy_id, "employer": employer, "role": role,
            "vacancy_url": vacancy_url, "source_verified": False,
            "status": "discovered", "created_at": self._now(),
            "submitted_at": None, "status_history": [
                {"status": "discovered", "at": self._now()}
            ],
        }
        self.applications[application_id] = record
        try:
            self.save()
            self._record("application_discovered", {"application_id": application_id,
                                                     "job_seeker_id": job_seeker_id})
        except Exception:
            self.applications.pop(application_id, None)
            raise
        return dict(record)

    def update_application_status(self, application_id, status, seeker_approved=False):
        record = self.applications.get(str(application_id))
        if record is None:
            raise ValueError("Application was not found.")
        status = self._text(status, "Status", required=True, limit=30).lower()
        if status not in self.APPLICATION_STATUSES:
            raise ValueError("Unsupported application status.")
        if status == "submitted" and seeker_approved is not True:
            raise ValueError("The job seeker must explicitly approve submission.")
        seeker = self.job_seekers.get(record["job_seeker_id"], {})
        if not seeker.get("consent_to_data_processing"):
            raise ValueError("The job seeker's data-processing consent is not active.")
        previous = copy.deepcopy(record)
        record["status"] = status
        if status == "submitted":
            record["submitted_at"] = self._now()
        record["status_history"].append({"status": status, "at": self._now()})
        try:
            self.save()
            self._record("application_status_changed", {
                "application_id": application_id, "status": status
            })
        except Exception:
            self.applications[application_id] = previous
            raise
        return dict(record)

    def confirm_placement(
        self, application_id, employer_confirmed=False,
        evidence_reference="", employer_fee_agreed=False,
        fee_amount=0, fee_currency="ZAR",
    ):
        application = self.applications.get(str(application_id))
        if application is None:
            raise ValueError("Application was not found.")
        if application.get("status") not in {"offer", "hired"}:
            raise ValueError("An offer or hired application status is required.")
        if employer_confirmed is not True or employer_fee_agreed is not True:
            raise ValueError("Employer hiring confirmation and fee agreement are required.")
        evidence_reference = self._text(
            evidence_reference, "Hiring evidence reference", required=True, limit=500
        )
        try:
            amount = float(fee_amount)
        except (TypeError, ValueError) as exc:
            raise ValueError("Employer fee amount must be numeric.") from exc
        if not math.isfinite(amount) or amount <= 0:
            raise ValueError("Employer fee must be a finite amount greater than zero.")
        currency = self._text(fee_currency, "Fee currency", required=True, limit=3).upper()
        if currency != "ZAR":
            raise ValueError("Only ZAR employer fees are supported by this initial release.")
        if any(p["application_id"] == application_id for p in self.placements.values()):
            raise ValueError("A placement is already recorded for this application.")
        placement_id = self._id("PLC")
        placement = {
            "placement_id": placement_id, "application_id": application_id,
            "job_seeker_id": application["job_seeker_id"],
            "employer": application["employer"], "role": application["role"],
            "evidence_reference": evidence_reference,
            "employer_confirmation_claimed": True,
            "employer_fee_agreement_claimed": True,
            "verification_status": "owner_reported_unverified",
            "fee_amount": round(amount, 2), "fee_currency": currency,
            "payer": "employer", "job_seeker_fee": 0,
            "payment_status": "agreed_unpaid", "confirmed_at": self._now(),
        }
        self.placements[placement_id] = placement
        try:
            self.save()
            self._record("employment_placement_confirmed", {
                "placement_id": placement_id, "application_id": application_id,
                "fee_amount": placement["fee_amount"], "fee_currency": currency,
            })
        except Exception:
            self.placements.pop(placement_id, None)
            raise
        return dict(placement)

    def list_applications(self, job_seeker_id=None):
        return [dict(item) for item in self.applications.values()
                if job_seeker_id is None or item["job_seeker_id"] == job_seeker_id]

    def list_placements(self):
        return [dict(item) for item in self.placements.values()]

    def status(self):
        """Return aggregate employment-network health without exposing PII."""
        active_consent = sum(
            1 for record in self.job_seekers.values()
            if isinstance(record, dict)
            and record.get("consent_to_data_processing") is True
            and record.get("status") == "active"
        )
        return {
            "version": self.VERSION,
            "status": "ready" if self.load_error is None else "unavailable",
            "job_seeker_count": len(self.job_seekers),
            "active_consent_count": active_consent,
            "application_count": len(self.applications),
            "placement_count": len(self.placements),
            "external_actions_enabled": False,
        }
