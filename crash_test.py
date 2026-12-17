import os
import sys
import time
import random
import signal
import subprocess
import tempfile

from reader.reader import verify_log

ITERATIONS = 10
MIN_WAIT_SECONDS = 2
MAX_WAIT_SECONDS = 5


def start_recorder(log_path):
    command = [
        sys.executable,
        "-m",
        "recorder.main",
        "--out",
        log_path,
        "--buffer",
        "1024",
    ]

    process = subprocess.Popen(
        command,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    return process


def crash_recorder(process):
    wait_time = random.uniform(MIN_WAIT_SECONDS, MAX_WAIT_SECONDS)

    print(f"Recorder running for {wait_time:.2f} seconds...")

    time.sleep(wait_time)

    if process.poll() is None:
        print("Killing recorder forcefully...")

        process.kill()
        process.wait()

        return True

    print("Recorder stopped unexpectedly before crash.")
    return False


def verify_crashed_log(log_path):
    result = verify_log(log_path)

    valid_records = result["valid_records"]
    sequence_gaps = result["sequence_gaps"]
    leftover_bytes = result["leftover_bytes"]

    print(f"Valid records: {valid_records}")
    print(f"Corrupt records: {result['corrupt_records']}")
    print(f"Sequence gaps: {sequence_gaps}")
    print(f"Leftover bytes: {leftover_bytes}")

    passed = (
        sequence_gaps == 0 and leftover_bytes <= 31 and result["corrupt_records"] == 0
    )

    return passed


def run_iteration(iteration):
    print(f"\n========== ITERATION {iteration} ==========")

    with tempfile.TemporaryDirectory() as temp_dir:
        log_path = os.path.join(temp_dir, "flight.log")

        process = start_recorder(log_path)

        crash_successful = crash_recorder(process)

        if not crash_successful:
            print("FAIL: Recorder exited before forced crash.")
            return False

        passed = verify_crashed_log(log_path)

        if passed:
            print(f"ITERATION {iteration}: PASS")
        else:
            print(f"ITERATION {iteration}: FAIL")

        return passed


def main():
    passed_count = 0
    failed_count = 0

    print("Starting Crash-Safe Data Recorder Crash Test")
    print(f"Total iterations: {ITERATIONS}")

    for iteration in range(1, ITERATIONS + 1):
        try:
            passed = run_iteration(iteration)

            if passed:
                passed_count += 1
            else:
                failed_count += 1

        except Exception as error:
            print(f"ITERATION {iteration}: ERROR - {error}")
            failed_count += 1

    print("\n========== FINAL SUMMARY ==========")
    print(f"Total iterations: {ITERATIONS}")
    print(f"Passed: {passed_count}")
    print(f"Failed: {failed_count}")

    if failed_count == 0:
        print("OVERALL RESULT: PASS")
    else:
        print("OVERALL RESULT: FAIL")


if __name__ == "__main__":
    main()
