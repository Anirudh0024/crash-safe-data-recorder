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

                # Wait for a record for at most 100 milliseconds
                record = self.ring_buffer.get(timeout=0.1)

                # Buffer closed and completely empty
                if record is None:
                    break

                # Timeout: check pending records
                if record == "TIMEOUT":

                    if records_since_sync > 0:
                        file.flush()
                        os.fsync(file.fileno())

                        records_since_sync = 0
                        last_sync_time = time.monotonic()

                    continue

                # Convert dictionary into 32-byte binary data
                binary_record = pack_record(
                    record["sensor_id"],
                    record["seq"],
                    record["timestamp_us"],
                    record["values"],
                )

                file.write(binary_record)

                self.records_written += 1
                records_since_sync += 1

                # Simulate slow disk if requested
                if self.slow_disk_ms > 0:
                    time.sleep(self.slow_disk_ms / 1000)

                current_time = time.monotonic()

                # Sync after 64 records or 100 milliseconds
                if records_since_sync >= 64 or current_time - last_sync_time >= 0.1:

                    file.flush()
                    os.fsync(file.fileno())

                    records_since_sync = 0
                    last_sync_time = time.monotonic()

            # Final sync after buffer is drained
            file.flush()
            os.fsync(file.fileno())

    def start(self):
        self.thread.start()

    def join(self):
        self.thread.join()
