import unittest
import time

from recorder.sensors import Sensor, SequenceCounter
from recorder.ring_buffer import RingBuffer


class TestSensors(unittest.TestCase):

    def test_sensor_generates_readings(self):

        rb = RingBuffer(100)
        counter = SequenceCounter()

        start_time = time.monotonic_ns()

        sensor = Sensor(
            sensor_id=1,
            frequency=100,
            ring_buffer=rb,
            start_time=start_time,
            sequence_counter=counter,
        )

        reading = sensor.generate_reading()

        self.assertEqual(len(reading), 3)

        for value in reading:
            self.assertIsInstance(value, float)

    def test_sequence_counter(self):

        counter = SequenceCounter()

        seq1, timestamp1 = counter.next(100)
        seq2, timestamp2 = counter.next(100)

        self.assertEqual(seq1, 0)
        self.assertEqual(seq2, 1)

        self.assertGreater(timestamp2, timestamp1)

    def test_three_sensors_run_together(self):

        rb = RingBuffer(1000)
        counter = SequenceCounter()

        start_time = time.monotonic_ns()

        sensors = [
            Sensor(1, 100, rb, start_time, counter),
            Sensor(2, 10, rb, start_time, counter),
            Sensor(3, 1, rb, start_time, counter),
        ]

        for sensor in sensors:
            sensor.start()

        time.sleep(2)

        for sensor in sensors:
            sensor.stop()

        for sensor in sensors:
            sensor.join()

        rb.close()

        records = []

        while True:
            record = rb.get()

            if record is None:
                break

            records.append(record)

        self.assertGreater(len(records), 0)

        sequences = [record["seq"] for record in records]

        self.assertEqual(sequences, list(range(len(records))))

        timestamps = [record["timestamp_us"] for record in records]

        self.assertEqual(timestamps, sorted(set(timestamps)))

        sensor_ids = {record["sensor_id"] for record in records}

        self.assertEqual(sensor_ids, {1, 2, 3})


if __name__ == "__main__":
    unittest.main()
