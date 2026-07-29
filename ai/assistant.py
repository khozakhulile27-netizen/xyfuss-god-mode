class Assistant:
    def ask(self, question):
        question = question.lower()

        if "python" in question:
            print("\nPython is an easy-to-learn programming language used for AI, automation, websites, and much more.")

        elif "ai" in question or "artificial intelligence" in question:
            print("\nArtificial Intelligence enables computers to learn from data and solve problems.")

        elif "business" in question:
            print("\nA successful business solves real problems for customers and earns profit by creating value.")

        elif "money" in question or "income" in question:
            print("\nThe best long-term income comes from valuable skills, building products, businesses, and investing wisely.")

        else:
            print("\nI'm still learning. Let's research and build the answer together!")
