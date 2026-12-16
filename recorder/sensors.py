import threading
import time
import random


class SequenceCounter:

    def __init__(self):
        self.value = 0
        self.last_timestamp = -1
        self.lock = threading.Lock()

    def next(self, timestamp_us):

        with self.lock:

            current = self.value
            self.value += 1

            if timestamp_us <= self.last_timestamp:
                timestamp_us = self.last_timestamp + 1

            self.last_timestamp = timestamp_us

            return current, timestamp_us


class Sensor:

    def __init__(self, sensor_id, frequency, ring_buffer, start_time, sequence_counter):

        self.sensor_id = sensor_id
        self.frequency = frequency
        self.ring_buffer = ring_buffer
        self.start_time = start_time
        self.sequence_counter = sequence_counter

        self.stop_event = threading.Event()

        self.thread = threading.Thread(target=self.run, daemon=True)

    def run(self):

        interval = 1 / self.frequency

        while not self.stop_event.is_set():

            values = self.generate_reading()

            def create_record():

                timestamp_us = (time.monotonic_ns() - self.start_time) // 1000

                seq, timestamp_us = self.sequence_counter.next(timestamp_us)

                return {
                    "sensor_id": self.sensor_id,
                    "seq": seq,
                    "timestamp_us": timestamp_us,
                    "values": values,
                }

            self.ring_buffer.put_factory(create_record)

            self.stop_event.wait(interval)

    def generate_reading(self):

        if self.sensor_id == 1:
            # IMU: acceleration x, y, z
            return (
                random.uniform(-10, 10),
                random.uniform(-10, 10),
                random.uniform(-10, 10),
            )

        elif self.sensor_id == 2:
            # GPS: latitude, longitude, altitude
            return (
                random.uniform(-90, 90),
                random.uniform(-180, 180),
                random.uniform(0, 5000),
            )

        elif self.sensor_id == 3:
            # Battery: voltage, percentage, reserved
            return (random.uniform(3.0, 4.2), random.uniform(0, 100), 0.0)

        else:
            raise ValueError("Invalid sensor ID")

    def start(self):
        self.thread.start()

    def stop(self):
        self.stop_event.set()

    def join(self):
        self.thread.join()
