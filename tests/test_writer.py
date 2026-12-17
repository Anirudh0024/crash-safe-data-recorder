import unittest
import tempfile
import os
import threading
from unittest.mock import patch
import time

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

                # Wait for timeout-based fsync.
                self.assertTrue(fsync_called.wait(timeout=2))

                rb.close()
                writer.join()

                self.assertGreaterEqual(mock_fsync.call_count, 1)

            self.assertEqual(writer.records_written, 1)

    def test_writer_syncs_after_64_records(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            file_path = os.path.join(temp_dir, "test.log")

            rb = RingBuffer(100)

            # Insert 65 records.
            for seq in range(65):
                rb.put(
                    {
                        "sensor_id": 1,
                        "seq": seq,
                        "timestamp_us": seq * 1000,
                        "values": (1.0, 2.0, 3.0),
                    }
                )

            rb.close()

            writer = Writer(rb, file_path)

            synced_file_sizes = []

            def fake_fsync(file_descriptor):
                file_size = os.fstat(file_descriptor).st_size
                synced_file_sizes.append(file_size)

            with patch("recorder.writer.os.fsync", side_effect=fake_fsync):
                writer.start()
                writer.join()

            # First sync should happen after 64 records.
            self.assertEqual(synced_file_sizes[0], 64 * RECORD_SIZE)

            # Final sync should include all 65 records.
            self.assertEqual(synced_file_sizes[-1], 65 * RECORD_SIZE)

            self.assertEqual(writer.records_written, 65)

    def test_writer_syncs_within_deadline_under_slow_disk(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            file_path = os.path.join(temp_dir, "slow_test.log")

            rb = RingBuffer(10)

            # Add 3 records.
            for seq in range(3):
                rb.put(
                    {
                        "sensor_id": 1,
                        "seq": seq,
                        "timestamp_us": seq * 1000,
                        "values": (1.0, 2.0, 3.0),
                    }
                )

            rb.close()

            # Simulate a slow disk: 250 ms delay per record.
            writer = Writer(rb, file_path, slow_disk_ms=250)

            write_times = []
            sync_times = []

            from recorder.writer import pack_record as original_pack_record

            def timed_pack_record(*args, **kwargs):
                write_times.append(time.monotonic())
                return original_pack_record(*args, **kwargs)

            def timed_fsync(file_descriptor):
                sync_times.append(time.monotonic())

            with patch(
                "recorder.writer.pack_record", side_effect=timed_pack_record
            ), patch("recorder.writer.os.fsync", side_effect=timed_fsync):
                writer.start()
                writer.join()

            self.assertEqual(writer.records_written, 3)

            # Every record must have a following fsync
            # within the 100 ms deadline, allowing 50 ms
            # for scheduling and test overhead.
            for write_time in write_times:

                following_syncs = [
                    sync_time for sync_time in sync_times if sync_time >= write_time
                ]

                self.assertTrue(following_syncs, "Record was not followed by an fsync")

                elapsed = following_syncs[0] - write_time

                self.assertLessEqual(
                    elapsed, 0.15, f"Record waited {elapsed:.3f}s for fsync"
                )


if __name__ == "__main__":
    unittest.main()
