print("=== Xyfuss God Mode v0.1 ===")

name = input("What is your name? ")

print(f"\nWelcome, {name}!")

choice = input("Who do you want to help today? (hospital/business/orphanage): ").lower()

if choice == "hospital":
    print("🏥 Xyfuss: Let's build AI that helps doctors and patients.")

elif choice == "business":
    print("📈 Xyfuss: Let's build AI that helps companies grow.")

elif choice == "orphanage":
    print("❤️ Xyfuss: Let's build technology that supports children and caregivers.")

elif choice == "science":
    print("🔬 Xyfuss: Science is the foundation of every great discovery. Let's explore, experiment, and build technology that improves humanity.")
else:
    print("🤖 Xyfuss: Every person matters. Let's keep learning together.")
