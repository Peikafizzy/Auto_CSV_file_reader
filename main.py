
import subprocess

print("=== AlarmAutomation Environment Test ===")

print("\n[TEST 1] Python execution")
print("Python is running successfully!")

print("\n[TEST 2] Calling Windows ipconfig.exe")

try:
    result = subprocess.run(
        ["ipconfig"],
        capture_output=True,
        text=True,
        timeout=10,
        shell=False
    )

    print("Return code:", result.returncode)

    if result.returncode == 0:
        print("\n[TEST 3] Captured Windows output:")
        print(result.stdout)
    else:
        print("Command failed:")
        print(result.stderr)

except FileNotFoundError:
    print("ipconfig.exe could not be found.")

except PermissionError:
    print("Windows denied permission to execute ipconfig.exe.")

except subprocess.TimeoutExpired:
    print("Command timed out.")

except OSError as error:
    print("Operating system error:", error)

print("\n=== Test completed ===")
