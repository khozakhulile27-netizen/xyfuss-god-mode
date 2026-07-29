class CommandCenter:

    def __init__(self):
        self.commands = {}

    def register(self, command, action, description=""):
        self.commands[command.lower()] = {
            "action": action,
            "description": description
        }

    def execute(self, command):

        command = command.strip().lower()

        if command == "":
            return

        if command == "help":
            self.help()
            return

        if command in self.commands:
            self.commands[command]["action"]()
        else:
            print(f"\nUnknown command: {command}")
            print("Type 'help' to see available commands.")

    def help(self):

        print("\n===== XYFUSS COMMAND CENTER =====")

        for command in sorted(self.commands):
            desc = self.commands[command]["description"]
            print(f"{command:<25} {desc}")

        print()
