import json

from core.kernel import XyfussKernel
from core.evolution_architect import EvolutionArchitect


def main():
    print("\n===================================")
    print("   XYFUSS KERNEL LAUNCHER")
    print("===================================")

    kernel = XyfussKernel()

    if kernel.boot():
        print("\n✓ Xyfuss Kernel started successfully.")
        kernel.status()

        # Evolution Architect is attached to the same repository root as
        # the running kernel. Its first release is read-only: it assesses
        # and plans but does not modify source files.
        evolution_architect = EvolutionArchitect(project_path=".")

        print("\n===== XYFUSS KERNEL COMMAND MODE =====")
        print("Type 'help' to see commands.")
        print("Evolution commands: evolution status | evolution assess")
        print("Use 'evolution build-plan <recommendation-id>' to prepare a plan.")
        print("Type 'exit' to leave command mode.")

        while True:
            try:
                command = input("\nXyfuss> ").strip()
                normalised = command.lower()

                if normalised in ("exit", "quit"):
                    print("\nLeaving Xyfuss command mode.")
                    break

                if normalised == "evolution status":
                    print(json.dumps(evolution_architect.status(), indent=2))
                    continue

                if normalised == "evolution assess":
                    report = evolution_architect.assess()
                    print(json.dumps(report, indent=2))
                    continue

                if normalised.startswith("evolution build-plan "):
                    recommendation_id = command[len("evolution build-plan "):].strip()
                    plan = evolution_architect.prepare_build_plan(
                        recommendation_id
                    )
                    print(json.dumps(plan, indent=2))
                    continue

                kernel.command_center.execute(command)

            except KeyboardInterrupt:
                print("\n\nLeaving Xyfuss command mode.")
                break

            except EOFError:
                print("\n\nLeaving Xyfuss command mode.")
                break

            except Exception as error:
                print(f"\nCommand error: {type(error).__name__}: {error}")
    else:
        print("\n✗ Xyfuss Kernel failed to start.")


if __name__ == "__main__":
    main()
