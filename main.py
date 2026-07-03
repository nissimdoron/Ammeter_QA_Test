import threading
import time

from Ammeters.Circutor_Ammeter import CircutorAmmeter
from Ammeters.Entes_Ammeter import EntesAmmeter
from Ammeters.Greenlee_Ammeter import GreenleeAmmeter
from Ammeters.client import request_current_from_ammeter
from src.testing.test_framework import AmmeterTestFramework


def run_greenlee_emulator():
    greenlee = GreenleeAmmeter(5001)
    greenlee.start_server()

def run_entes_emulator():
    entes = EntesAmmeter(5002)
    entes.start_server()

def run_circutor_emulator():
    circutor = CircutorAmmeter(5003)
    circutor.start_server()

if __name__ == "__main__":
    # Start each ammeter in a separate thread
    threading.Thread(target=run_greenlee_emulator, daemon=True).start()
    threading.Thread(target=run_entes_emulator, daemon=True).start()
    threading.Thread(target=run_circutor_emulator, daemon=True).start()

    # Wait for the servers to start, if you have problem restarting the servers between runs try increasing sleep time.
    time.sleep(5)

    # Single measurement from each ammeter.
    # Fix: each emulator only answers its exact full command (see README.md),
    # the original calls sent a truncated command (e.g. b'MEASURE_GREENLEE') and got no reply.
    request_current_from_ammeter(5001, b'MEASURE_GREENLEE -get_measurement')
    request_current_from_ammeter(5002, b'MEASURE_ENTES -get_data')
    request_current_from_ammeter(5003, b'MEASURE_CIRCUTOR -get_measurement')

    # Full test run: sampling + statistics + archiving, driven by config/config.yaml
    framework = AmmeterTestFramework()
    results = {name: framework.run_test(name) for name in framework.config["ammeters"]}

    for name, result in results.items():
        print(f"\n=== {name.upper()} (test_id: {result['test_id']}) ===")
        for metric, value in result["statistics"].items():
            unit = "" if metric == "count" else " A"  # all metrics are currents in Amperes
            print(f"  {metric}: {value}{unit}")
        if framework.config["analysis"]["visualization"]["enabled"]:
            print(framework.ascii_chart(result["samples"]))

    print("\n=== Ammeter comparison ===")
    print(framework.compare_ammeters(results))
