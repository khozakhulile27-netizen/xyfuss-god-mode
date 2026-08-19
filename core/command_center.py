class CommandCenter:

    def __init__(self, authentication=None):
        self.commands = {}
        self.authentication = authentication

    def register(
        self,
        command,
        action,
        description="",
        requires_authentication=False,
    ):
        self.commands[command.lower()] = {
            "action": action,
            "description": description,
            "requires_authentication": requires_authentication,
        }

    def execute(self, command):

        command = command.strip().lower()

        if command == "":
            return

        if command == "help":
            self.help()
            return

        if command in self.commands:
            entry = self.commands[command]

            if entry["requires_authentication"]:
                if self.authentication is None:
                    print("\nAuthentication service unavailable.")
                    return

                try:
                    self.authentication.require_authentication()
                except PermissionError as error:
                    print(f"\n✗ {error}")
                    return

            entry["action"]()

        else:
            print(f"\nUnknown command: {command}")
            print("Type 'help' to see available commands.")

    def help(self):

        print("\n===== XYFUSS COMMAND CENTER =====")

        for command in sorted(self.commands):
            desc = self.commands[command]["description"]
            print(f"{command:<25} {desc}")

        print()
