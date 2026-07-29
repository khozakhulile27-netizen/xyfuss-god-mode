from core.engine import XyfussEngine
from knowledge.knowledge import KnowledgeEngine
from ai.ai_engine import AIEngine
from tasks.task_manager import TaskManager

engine = XyfussEngine()
knowledge = KnowledgeEngine()
ai = AIEngine()
tasks = TaskManager()


class Memory:
    def __init__(self):
        self.data = {}

    def save(self, key, value):
        self.data[key] = value
        print("Memory saved.")

    def recall(self, key):
        print(self.data.get(key, "No memory found."))

    def show_all(self):
        if not self.data:
            print("No memories saved.")
            return

        print("\n===== MEMORY =====")
        for key, value in self.data.items():
            print(f"{key}: {value}")


class Notes:
    def __init__(self):
        self.notes = []

    def add_note(self):
        note = input("Enter note: ")
        self.notes.append(note)
        print("Note added.")

    def view_notes(self):
        if not self.notes:
            print("No notes.")
            return

        print("\n===== NOTES =====")
        for i, note in enumerate(self.notes, start=1):
            print(f"{i}. {note}")

    def delete_note(self):
        if self.notes:
            deleted = self.notes.pop()
            print(f"Deleted: {deleted}")
        else:
            print("No notes.")


memory = Memory()
notes = Notes()


def welcome():
    print("\n==============================")
    print("      XYFUSS GOD MODE")
    print("==============================")
    print("1. Hospital")
    print("2. Business")
    print("3. Orphanage")
    print("4. Science")
    print("5. Robotics")
    print("6. Education")
    print("7. Finance")
    print("8. Artificial Intelligence")
    print("9. System Status")
    print("10. Knowledge Topics")
    print("11. Learn a Topic")
    print("12. Save Memory")
    print("13. Show Memory")
    print("14. AI Assistant")
    print("15. Notes")
    print("16. Task Manager")
    print("17. Calendar")
    print("18. Exit")


def assistant():
    print("\n🤖 Xyfuss Assistant")
    question = input("Ask me: ")
    print("I will learn to answer:", question)


engine.start()

while True:
    welcome()

    choice = input("\nChoose an option (1-18): ")

    if choice == "1":
        print("🏥 Building AI for hospitals.")

    elif choice == "2":
        print("📈 Building AI for businesses.")

    elif choice == "3":
        print("❤️ Supporting orphanages.")

    elif choice == "4":
        print("🔬 Advancing science.")

    elif choice == "5":
        print("🤖 Developing robotics.")

    elif choice == "6":
        print("📚 Education technology.")

    elif choice == "7":
        print("💰 Finance and investing.")

    elif choice == "8":
        ai.show_skills()

    elif choice == "9":
        engine.status()

    elif choice == "10":
        knowledge.list_topics()

    elif choice == "11":
        topic = input("Enter a topic: ")
        knowledge.learn(topic)

    elif choice == "12":
        key = input("Memory name: ")
        value = input("Memory value: ")
        memory.save(key, value)

    elif choice == "13":
        memory.show_all()

    elif choice == "14":
        assistant()

    elif choice == "15":
        while True:
            print("\n===== NOTES =====")
            print("1. Add Note")
            print("2. View Notes")
            print("3. Delete Note")
            print("4. Back")

            note_choice = input("Choose: ")

            if note_choice == "1":
                notes.add_note()

            elif note_choice == "2":
                notes.view_notes()

            elif note_choice == "3":
                notes.delete_note()

            elif note_choice == "4":
                break

            else:
                print("Invalid option.")

    elif choice == "16":
        while True:
            print("\n===== TASK MANAGER =====")
            print("1. Add Task")
            print("2. View Tasks")
            print("3. Complete Task")
            print("4. Delete Task")
            print("5. Back")

            task_choice = input("Choose: ")

            if task_choice == "1":
                tasks.add_task()

            elif task_choice == "2":
                tasks.view_tasks()

            elif task_choice == "3":
                tasks.complete_task()

            elif task_choice == "4":
                tasks.delete_task()

            elif task_choice == "5":
                break

            else:
                print("Invalid option.")

    elif choice == "17":
        print("\n📅 Calendar module coming soon.")

    elif choice == "18":
        print("\nGoodbye, Founder Sidney!")
        break

    else:
        print("❌ Invalid choice.")
