import unittest

from recorder.record_format import pack_record, unpack_record, RECORD_SIZE


class TestRecordFormat(unittest.TestCase):

    def test_record_pack_and_unpack(self):

        original_values = (1.25, 2.50, 9.81)

        record = pack_record(
            sensor_id=1, seq=0, timestamp_us=1000000, values=original_values
        )

        self.assertEqual(len(record), RECORD_SIZE)

        decoded = unpack_record(record)

        self.assertEqual(decoded["sensor_id"], 1)
        self.assertEqual(decoded["seq"], 0)
        self.assertEqual(decoded["timestamp_us"], 1000000)
        for actual, expected in zip(decoded["values"], original_values):
            self.assertAlmostEqual(actual, expected, places=5)


if __name__ == "__main__":
    unittest.main()
