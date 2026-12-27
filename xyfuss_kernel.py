
from core.kernel import XyfussKernel


def main():
    print("\n===================================")
    print("   XYFUSS KERNEL LAUNCHER")
    print("===================================")

    kernel = XyfussKernel()

    if kernel.boot():
        print("\n✓ Xyfuss Kernel started successfully.")
        kernel.status()


        print("\n===== XYFUSS KERNEL COMMAND MODE =====")
        print("Type 'help' to see commands.")
        print("Evolution commands: evolution status | evolution assess | evolution build plan | evolution build status | evolution build propose | evolution build decide | evolution build execute")
        print("Type 'exit' to leave command mode.")

        while True:
            try:
                command = input("\nXyfuss> ").strip()

                if command.lower() in ("exit", "quit"):
                    print("\nLeaving Xyfuss command mode.")
                    break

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
