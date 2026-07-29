class Notes:
    def __init__(self):
        self.notes = []

    def add_note(self):
        note = input("Enter your note: ")
        self.notes.append(note)
        print("✅ Note saved.")

    def view_notes(self):
        if not self.notes:
            print("No notes available.")
            return

        print("\n=== YOUR NOTES ===")
        for i, note in enumerate(self.notes, start=1):
            print(f"{i}. {note}")

    def delete_note(self):
        self.view_notes()

        if not self.notes:
            return

        try:
            number = int(input("Enter note number to delete: "))
            removed = self.notes.pop(number - 1)
            print(f"Deleted: {removed}")
        except (ValueError, IndexError):
            print("Invalid note number.")
