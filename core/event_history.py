import json
import os
from datetime import datetime


class EventHistory:

    def __init__(self):
        self.file = "data/events.json"

        os.makedirs("data", exist_ok=True)

        if not os.path.exists(self.file):
            with open(self.file, "w") as f:
                json.dump([], f, indent=4)

    def record(self, event_name, data=None):

        with open(self.file, "r") as f:
            events = json.load(f)

        events.append({
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "event": event_name,
            "data": data
        })

        with open(self.file, "w") as f:
            json.dump(events, f, indent=4)

    def show(self):

        with open(self.file, "r") as f:
            events = json.load(f)

        print("\n===== XYFUSS EVENT HISTORY =====")

        if not events:
            print("No events recorded.")
            return

        for event in events:
            print(f"[{event['time']}] {event['event']}")

            if event["data"]:
                print(f"  Data: {event['data']}")

    def clear(self):

        with open(self.file, "w") as f:
            json.dump([], f, indent=4)

        print("Event history cleared.")
