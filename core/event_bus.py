class EventBus:

    def __init__(self):
        self.listeners = {}

    def subscribe(self, event_name, callback):

        event_name = event_name.lower()

        if event_name not in self.listeners:
            self.listeners[event_name] = []

        self.listeners[event_name].append(callback)

    def publish(self, event_name, data=None):

        event_name = event_name.lower()

        print(f"\n[EVENT] {event_name}")

        if event_name not in self.listeners:
            return

        for callback in self.listeners[event_name]:
            callback(data)

    def show_events(self):

        print("\n===== REGISTERED EVENTS =====")

        if not self.listeners:
            print("No events registered.")
            return

        for event in sorted(self.listeners):
            print(f"{event} ({len(self.listeners[event])} listener(s))")
