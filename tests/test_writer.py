import unittest
import tempfile
import os
import threading
from unittest.mock import patch

from recorder.ring_buffer import RingBuffer
from recorder.writer import Writer
from recorder.record_format import unpack_record, RECORD_SIZE


class TestWriter(unittest.TestCase):

    def test_writer_saves_records(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            file_path = os.path.join(temp_dir, "test.log")

            rb = RingBuffer(10)

            rb.put(
                {
                    "sensor_id": 1,
                    "seq": 0,
                    "timestamp_us": 100,
                    "values": (1.0, 2.0, 3.0),
                }
            )

            rb.put(
                {
                    "sensor_id": 2,
                    "seq": 1,
                    "timestamp_us": 200,
                    "values": (28.6, 77.2, 200.0),
                }
            )

            rb.close()

            writer = Writer(rb, file_path)

            writer.start()
            writer.join()

            self.assertEqual(writer.records_written, 2)

            self.assertEqual(os.path.getsize(file_path), 2 * RECORD_SIZE)

            with open(file_path, "rb") as file:
                first = unpack_record(file.read(RECORD_SIZE))
                second = unpack_record(file.read(RECORD_SIZE))

            self.assertEqual(first["seq"], 0)
            self.assertEqual(second["seq"], 1)

            self.assertEqual(first["sensor_id"], 1)
            self.assertEqual(second["sensor_id"], 2)

    def test_negative_slow_disk_value(self):

        rb = RingBuffer(10)

        with self.assertRaises(ValueError):
            Writer(rb, "test.log", slow_disk_ms=-1)

    def test_writer_syncs_after_timeout(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            file_path = os.path.join(temp_dir, "test.log")

            rb = RingBuffer(10)

            rb.put(
                {
                    "sensor_id": 1,
                    "seq": 0,
                    "timestamp_us": 100,
                    "values": (1.0, 2.0, 3.0),
                }
            )

            writer = Writer(rb, file_path)

            fsync_called = threading.Event()

            def fake_fsync(file_descriptor):
                fsync_called.set()

            with patch(
                "recorder.writer.os.fsync", side_effect=fake_fsync
            ) as mock_fsync:

                writer.start()

                # Wait for timeout-based fsync
                self.assertTrue(fsync_called.wait(timeout=2))

                rb.close()
                writer.join()

                self.assertGreaterEqual(mock_fsync.call_count, 1)

            self.assertEqual(writer.records_written, 1)


if __name__ == "__main__":
    unittest.main()
