import threading
import time
import os

from recorder.record_format import pack_record


class Writer:

    def __init__(self, ring_buffer, output_path, slow_disk_ms=0):

        if slow_disk_ms < 0:
            raise ValueError("slow_disk_ms cannot be negative")

        self.ring_buffer = ring_buffer
        self.output_path = output_path
        self.slow_disk_ms = slow_disk_ms

        self.records_written = 0

        self.thread = threading.Thread(target=self.run, daemon=True)

    def run(self):

        last_sync_time = time.monotonic()
        records_since_sync = 0

        with open(self.output_path, "ab") as file:

            while True:

                record = self.ring_buffer.get(timeout=0.1)

                if record is None:
                    break

                if record == "TIMEOUT":

                    if records_since_sync > 0:
                        file.flush()
                        os.fsync(file.fileno())

                        records_since_sync = 0
                        last_sync_time = time.monotonic()

                    continue

                binary_record = pack_record(
                    record["sensor_id"],
                    record["seq"],
                    record["timestamp_us"],
                    record["values"],
                )

                file.write(binary_record)

                self.records_written += 1
                records_since_sync += 1

                current_time = time.monotonic()

                # Sync immediately after 64 records or 100 ms.
                if records_since_sync >= 64 or current_time - last_sync_time >= 0.1:
                    file.flush()
                    os.fsync(file.fileno())

                    records_since_sync = 0
                    last_sync_time = time.monotonic()

                # Simulate slow disk without missing the
                # 100 ms synchronization deadline.
                remaining_delay = self.slow_disk_ms / 1000

                while remaining_delay > 0:

                    if records_since_sync > 0:

                        time_until_sync = 0.1 - (time.monotonic() - last_sync_time)

                        if time_until_sync <= 0:
                            file.flush()
                            os.fsync(file.fileno())

                            records_since_sync = 0
                            last_sync_time = time.monotonic()
                            continue

                        sleep_time = min(remaining_delay, time_until_sync)

                    else:
                        sleep_time = remaining_delay

                    time.sleep(sleep_time)
                    remaining_delay -= sleep_time

                    if (
                        records_since_sync > 0
                        and time.monotonic() - last_sync_time >= 0.1
                    ):
                        file.flush()
                        os.fsync(file.fileno())

                        records_since_sync = 0
                        last_sync_time = time.monotonic()

            # Final sync after draining the buffer.
            file.flush()
            os.fsync(file.fileno())

    def start(self):
        self.thread.start()

    def join(self):
        self.thread.join()
