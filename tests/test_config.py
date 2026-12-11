from src.config.settings import load_settings, load_machines


def test_configuration():
    settings = load_settings()
    machines = load_machines()

    print("\n===== CONFIGURATION TEST =====")

    print(f"Environment: {settings['environment']}")
    print(f"Debug: {settings['debug']}")
    print(
        f"Collection interval: "
        f"{settings['collection_interval_seconds']}"
    )

    print("\nMachines:")

    for machine in machines:
        print(f"Machine: {machine['machine_id']}")
        print(f"Enabled: {machine['enabled']}")
        print(f"Source: {machine['source_directory']}")

    print("\nConfiguration loaded successfully.")


if __name__ == "__main__":
    test_configuration()