import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from recorder.record_format import pack_record
from reader.reader import (
    verify_log,
    dump_log,
    read_record_at,
    find_start_index,
)


class TestReader(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.log_path = os.path.join(self.temp_dir.name, "test.log")

        # Create 10 valid records with increasing timestamps.
        with open(self.log_path, "wb") as file:
            for seq in range(10):
                sensor_id = 1 if seq % 2 == 0 else 2

                record = pack_record(sensor_id, seq, seq * 1_000_000, (1.0, 2.0, 3.0))

                file.write(record)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_normal_log_verification(self):
        result = verify_log(self.log_path)

        self.assertEqual(result["valid_records"], 10)
        self.assertEqual(result["corrupt_records"], 0)
        self.assertEqual(result["leftover_bytes"], 0)
        self.assertEqual(result["sequence_gaps"], 0)

    def test_corrupted_record(self):
        with open(self.log_path, "r+b") as file:
            file.seek(3 * 32)
            file.write(b"XXXXXXXX")

        result = verify_log(self.log_path)

        self.assertEqual(result["valid_records"], 9)
        self.assertEqual(result["corrupt_records"], 1)
        self.assertEqual(result["sequence_gaps"], 1)

    def test_leftover_bytes(self):
        with open(self.log_path, "ab") as file:
            file.write(b"1234567")

        result = verify_log(self.log_path)

        self.assertEqual(result["valid_records"], 10)
        self.assertEqual(result["leftover_bytes"], 7)

    def test_sensor_filter(self):
        output = io.StringIO()

        with redirect_stdout(output):
            dump_log(self.log_path, sensor="imu")

        result = output.getvalue()

        self.assertIn("IMU", result)
        self.assertNotIn("GPS", result)

    def test_binary_search(self):
        with open(self.log_path, "rb") as file:
            index = find_start_index(file, 10, 5_000_000)

        self.assertEqual(index, 5)

    def test_read_record_at(self):
        with open(self.log_path, "rb") as file:
            record = read_record_at(file, 4)

        self.assertIsNotNone(record)
        self.assertEqual(record["seq"], 4)
        self.assertEqual(record["timestamp_us"], 4_000_000)

    def test_binary_search_with_corrupted_midpoint(self):
        # Corrupt record at index 5 (the expected search midpoint).
        with open(self.log_path, "r+b") as file:
            file.seek(5 * 32)
            file.write(b"XXXXXXXX")

        with open(self.log_path, "rb") as file:
            index = find_start_index(file, 10, 5_000_000)

        # The nearest valid record after the damaged slot is index 6.
        self.assertEqual(index, 6)

    def test_binary_search_with_multiple_corrupt_records(self):
        # Corrupt three consecutive records: indices 4, 5 and 6.
        with open(self.log_path, "r+b") as file:
            file.seek(4 * 32)
            file.write(b"\x00" * (3 * 32))

        with open(self.log_path, "rb") as file:
            index = find_start_index(file, 10, 7_000_000)

        # First valid record at or after 7 seconds is index 7.
        self.assertEqual(index, 7)


if __name__ == "__main__":
    unittest.main()
