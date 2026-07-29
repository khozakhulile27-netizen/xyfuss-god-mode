class ServiceRegistry:

    def __init__(self):
        self.services = {}

    def register(self, name, service):

        name = name.lower()

        self.services[name] = service

        print(f"Service registered: {name}")

    def get(self, name):

        return self.services.get(name.lower())

    def exists(self, name):

        return name.lower() in self.services

    def remove(self, name):

        name = name.lower()

        if name in self.services:
            del self.services[name]
            print(f"Service removed: {name}")

    def list_services(self):

        print("\n===== REGISTERED SERVICES =====")

        if not self.services:
            print("No services registered.")
            return

        for name in sorted(self.services):
            print(f"✓ {name}")
