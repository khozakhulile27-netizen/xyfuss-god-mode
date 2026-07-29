from knowledge.topics import TOPICS


class KnowledgeEngine:
    def __init__(self):
        self.topics = TOPICS

    def list_topics(self):
        print("\nAvailable Topics:")
        for topic in sorted(self.topics):
            print(f"- {topic}")

    def learn(self, topic):
        topic = topic.lower().strip()

        if topic in self.topics:
            print(f"\n{self.topics[topic]}")
        else:
            print("\nTopic not found.")
