from config.settings import load_machines

machines = load_machines()

for machine in machines:
    print(
        machine["machine_id"],
        machine["ip_address"],
        machine["share_name"]
    )