class AIEngine:
    def __init__(self):
        self.skills = [
            "Python Programming",
            "Artificial Intelligence",
            "Machine Learning",
            "Deep Learning",
            "Data Science",
            "Robotics",
            "Cybersecurity",
            "Cloud Computing",
            "Web Development",
            "Mobile App Development",
            "Business Strategy",
            "Finance",
            "Healthcare AI",
            "Education Technology",
            "Automation",
            "Leadership",
            "Communication",
            "Entrepreneurship",
            "Problem Solving",
            "Research"
        ]

    def show_skills(self):
        print("\n=== AI Skills ===")
        for i, skill in enumerate(self.skills, 1):
            print(f"{i}. {skill}")
