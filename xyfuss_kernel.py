from core.kernel import XyfussKernel


def main():
    print("\n===================================")
    print("   XYFUSS KERNEL LAUNCHER")
    print("===================================")

    kernel = XyfussKernel()

    if kernel.boot():
        print("\n✓ Xyfuss Kernel started successfully.")
        kernel.status()
    else:
        print("\n✗ Xyfuss Kernel failed to start.")


if __name__ == "__main__":
    main()
