class EventBus:

    def __init__(self):
        self.listeners = {}
        self.global_listeners = []

    def subscribe(self, event_name, callback):
        event_name = event_name.lower()

        if event_name not in self.listeners:
            self.listeners[event_name] = []

        if callback not in self.listeners[event_name]:
            self.listeners[event_name].append(callback)

    def subscribe_all(self, callback):
        if callback not in self.global_listeners:
            self.global_listeners.append(callback)

    def unsubscribe(self, event_name, callback):
        event_name = event_name.lower()

        listeners = self.listeners.get(event_name, [])

        if callback in listeners:
            listeners.remove(callback)

    def unsubscribe_all(self, callback):
        if callback in self.global_listeners:
            self.global_listeners.remove(callback)

    def publish(self, event_name, data=None):
        event_name = event_name.lower()

        print(f"\n[EVENT] {event_name}")

        # Global listeners receive the event name and data.
        for callback in list(self.global_listeners):
            try:
                callback(event_name, data)
            except Exception as error:
                print(
                    f"[EVENT LISTENER ERROR] "
                    f"{error}"
                )

        # Specific listeners keep the original API:
        # callback(data)
        for callback in list(
            self.listeners.get(event_name, [])
        ):
            try:
                callback(data)
            except Exception as error:
                print(
                    f"[EVENT LISTENER ERROR] "
                    f"{error}"
                )

    def show_events(self):

        print("\n===== REGISTERED EVENTS =====")

        if not self.listeners and not self.global_listeners:
            print("No events registered.")
            return

        for event in sorted(self.listeners):
            print(
                f"{event} "
                f"({len(self.listeners[event])} listener(s))"
            )

        if self.global_listeners:
            print(
                f"* global listeners: "
                f"{len(self.global_listeners)}"
            )
