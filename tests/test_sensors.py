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


if __name__ == "__main__":
    unittest.main()
