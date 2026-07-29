from datetime import datetime


class Scheduler:

    def __init__(self):
        self.jobs = []

    def add_job(self, name, action, description=""):

        self.jobs.append({
            "name": name,
            "action": action,
            "description": description
        })

        print(f"Job registered: {name}")

    def run_job(self, name):

        for job in self.jobs:

            if job["name"] == name:

                print(f"\nRunning job: {name}")
                job["action"]()
                return

        print("Job not found.")

    def run_all(self):

        print("\n===== RUNNING SCHEDULED JOBS =====")

        if not self.jobs:
            print("No jobs registered.")
            return

        for job in self.jobs:
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] {job['name']}")
            job["action"]()

    def list_jobs(self):

        print("\n===== SCHEDULED JOBS =====")

        if not self.jobs:
            print("No scheduled jobs.")
            return

        for job in self.jobs:
            print(f"• {job['name']}")

            if job["description"]:
                print(f"  {job['description']}")
