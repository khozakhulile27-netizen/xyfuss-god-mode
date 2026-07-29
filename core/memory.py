class Memory:
    def __init__(self):
        self.data = {}

    def remember(self, key, value):
        self.data[key] = value
        print(f"\nRemembered: {key}")

    def recall(self, key):
        if key in self.data:
            print(f"\n{key}: {self.data[key]}")
        else:
            print("\nI don't know that yet.")

    def show_all(self):
        if not self.data:
            print("\nMemory is empty.")
            return

        print("\n=== Memory ===")
        for key, value in self.data.items():
            print(f"{key}: {value}")
