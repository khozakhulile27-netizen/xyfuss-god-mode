from core.engine import XyfussEngine
from core.kernel import XyfussKernel
from core.guardian_report import GuardianReport
from core.module_discovery import ModuleDiscovery
from core.module_blueprint import ModuleBlueprint
from knowledge.knowledge import KnowledgeEngine
from ai.ai_engine import AIEngine


# Start the central kernel before opening the legacy menu.
kernel = XyfussKernel()
if not kernel.boot():
    raise SystemExit("Xyfuss kernel boot failed; menu not started.")

engine = XyfussEngine()

# Reuse the kernel-owned service instances.
memory = kernel.memory
tracker = kernel.tracker
guardian = kernel.guardian
backup = kernel.backup
tasks = kernel.task_manager

# Preserve the existing menu-specific components.
report = GuardianReport()
discovery = ModuleDiscovery()
blueprint = ModuleBlueprint()
knowledge = KnowledgeEngine()
ai = AIEngine()


class Notes:

    def __init__(self):
        self.notes = []

    def add_note(self):
        note = input("Enter note: ")
        self.notes.append(note)
        print("Note added.")

    def view_notes(self):

        if not self.notes:
            print("\nNo notes.")
            return

        print("\n===== NOTES =====")

        for i, note in enumerate(self.notes, start=1):
            print(f"{i}. {note}")

    def delete_note(self):

        if self.notes:
            print("Deleted:", self.notes.pop())

        else:
            print("No notes.")


notes = Notes()


def welcome():

    print("""
==============================
       XYFUSS GOD MODE
==============================

1. Hospital
2. Business
3. Orphanage
4. Science
5. Robotics
6. Education
7. Finance
8. Artificial Intelligence
9. System Status
10. Knowledge Topics
11. Learn Topic
12. Save Memory
13. Show Memory
14. Search Memory
15. AI Assistant
16. Notes
17. Task Manager
18. Project Status
19. Guardian Status
20. Ownership Identity
21. Audit History
22. Check File Integrity
23. Exit
24. Create Backup
25. Show Backups
26. Guardian Report
27. Discover Modules
28. Module Blueprint
29. Online Work
30. Authentication

===== FOURTEEN SPECIALIST AGENTS =====
01. Education Agent [ACTIVE HANDLER]
02. Cash Agent [CATALOGUED - NOT YET IMPLEMENTED]
03. Health Agent [CATALOGUED - NOT YET IMPLEMENTED]
04. Politics and Civic Understanding Agent [CATALOGUED - NOT YET IMPLEMENTED]
05. Guidance Agent [CATALOGUED - NOT YET IMPLEMENTED]
06. Talent Agent [ACTIVE HANDLER]
07. Safety Agent [CATALOGUED - NOT YET IMPLEMENTED]
08. Research and Evidence Agent [CATALOGUED - NOT YET IMPLEMENTED]
09. Coding and Engineering Agent [CATALOGUED - NOT YET IMPLEMENTED]
10. Execution and Delivery Agent [CATALOGUED - NOT YET IMPLEMENTED]
11. Payment and Revenue Agent [CATALOGUED - NOT YET IMPLEMENTED]
12. Memory and Learning Agent [CATALOGUED - NOT YET IMPLEMENTED]
13. Opportunity Verification Agent [CATALOGUED - NOT YET IMPLEMENTED]

14. World Information Agent [ACTIVE HANDLER - SearXNG REQUIRED]

Central Intelligence coordinates all 14 specialists.

""")


def assistant():
    """Use the same kernel-wide conversation gateway as the online assistant."""
    kernel.command_center.execute("talk")



def online_work_menu():
    """Expose existing online-work services without bypassing approval controls."""
    while True:
        print("""
===== XYFUSS ONLINE WORK =====
1. Run Opportunity Discovery
2. Review Saved Work Candidates
3. Verify Legitimacy
4. Understand Requirements
5. Match Capabilities
6. Review Qualified Opportunities
7. Prepare Work Mission
8. Review Pending Approvals
9. Execute Approved Mission
10. Verify Work Results
11. Prepare and Track Delivery
12. Track Payments
13. Review Verified Learning
14. Online System Status
15. Back to Main Menu
""")
        option = input("Choose online-work option: ").strip()

        if option == "1":
            # Preserve Command Center authentication enforcement.
            kernel.command_center.execute("work discover")

        elif option == "2":
            kernel.command_center.execute("work candidates")

        elif option == "3":
            kernel.command_center.execute("work legitimacy")
        elif option == "4":
            kernel.command_center.execute("work requirements")

        elif option == "5":
            # Use the existing authenticated, read-only matching command.
            kernel.command_center.execute("work match")

        elif option == "6":
            kernel.command_center.execute("work qualified")

        elif option == "12":
            kernel.command_center.execute("revenue transactions")

        elif option == "7":
            kernel.command_center.execute("work mission prepare")

        elif option == "8":
            kernel.command_center.execute("work approvals")

        elif option == "9":
            kernel.command_center.execute("work mission execute")
        elif option == "10":
            kernel.command_center.execute("work results")
        elif option == "11":
            kernel.command_center.execute("work delivery status")

        elif option == "13":
            kernel.command_center.execute("verified learning")

        elif option == "14":
            kernel.command_center.execute("opportunity status")
            kernel.command_center.execute("revenue")

        elif option == "15":
            break

        else:
            print("Invalid option. Choose a number from 1 to 15.")

def authentication_menu():
    """Expose the existing authentication commands."""
    while True:
        print("""
===== XYFUSS AUTHENTICATION =====
1. Authentication Status
2. Log In
3. Set Up Initial Identity
4. Log Out
5. Back to Main Menu
""")
        option = input("Choose authentication option: ").strip()

        if option == "1":
            kernel.command_center.execute("authentication status")
        elif option == "2":
            kernel.command_center.execute("authentication login")
        elif option == "3":
            kernel.command_center.execute("authentication setup")
        elif option == "4":
            kernel.command_center.execute("authentication logout")
        elif option == "5":
            break
        else:
            print("Invalid option. Choose a number from 1 to 5.")


engine.start()


while True:

    welcome()

    choice = input("Choose option: ")


    if choice == "1":
        print("🏥 Hospital technology module.")

    elif choice == "2":
        print("📈 Business intelligence module.")

    elif choice == "3":
        print("❤️ Social impact module.")

    elif choice == "4":
        print("🔬 Science module.")

    elif choice == "5":
        print("🤖 Robotics module.")

    elif choice == "6":
        print("📚 Education module.")

    elif choice == "7":
        print("💰 Finance module.")

    elif choice == "8":
        ai.show_skills()

    elif choice == "9":
        engine.status()

    elif choice == "10":
        knowledge.list_topics()

    elif choice == "11":

        topic = input("Topic: ")
        knowledge.learn(topic)

    elif choice == "12":

        key = input("Memory name: ")
        value = input("Memory value: ")

        memory.remember(key, value)

    elif choice == "13":

        memory.show_all()

    elif choice == "14":

        word = input("Search memory: ")
        memory.search(word)

    elif choice == "15":

        assistant()


    elif choice == "16":

        while True:

            print("""
===== NOTES =====

1. Add Note
2. View Notes
3. Delete Note
4. Back
""")

            option = input("Choose: ")

            if option == "1":
                notes.add_note()

            elif option == "2":
                notes.view_notes()

            elif option == "3":
                notes.delete_note()

            elif option == "4":
                break


    elif choice == "17":

        while True:

            print("""
===== TASK MANAGER =====

1. Add Task
2. View Tasks
3. Complete Task
4. Delete Task
5. Back
""")

            option = input("Choose: ")

            if option == "1":
                tasks.add_task()

            elif option == "2":
                tasks.view_tasks()

            elif option == "3":
                tasks.complete_task()

            elif option == "4":
                tasks.delete_task()

            elif option == "5":
                break


    elif choice == "18":

        tracker.status()


    elif choice == "19":

        guardian.status()


    elif choice == "20":

        guardian.identity()


    elif choice == "21":

        guardian.history()


    elif choice == "22":

        file = input("File to check: ")
        guardian.check_file(file)


    elif choice == "24":

        file = input("File to backup: ")
        backup.backup_file(file)


    elif choice == "25":

        backup.list_backups()


    elif choice == "26":

        report.generate()


    elif choice == "27":

        discovery.report()


    elif choice == "28":

        blueprint.show()


    elif choice == "29":
        online_work_menu()

    elif choice == "30":
        authentication_menu()

    elif choice == "23":

        print("\nGoodbye, Founder Sidney!")
        break


    else:

        print("Invalid option.")
