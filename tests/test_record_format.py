import unittest
import zlib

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

    # To verify pack record size is 32 bytes or not
    def test_record_size(self):
        record = pack_record(
            sensor_id=1, seq=0, timestamp_us=1000000, values=(1.25, 2.50, 9.81)
        )
        self.assertEqual(len(record), 32)

    # To verify CRC calculation
    def test_crc_standard_value(self):
        data = b"123456789"
        checksum = zlib.crc32(data) & 0xFFFFFFFF
        self.assertEqual(checksum, 0xCBF43926)

    # Corrupted record
    def test_corrupted_record(self):
        record = pack_record(
            sensor_id=1, seq=0, timestamp_us=1000000, values=(1.24, 2.50, 9.81)
        )
        damaged_record = bytearray(record)
        damaged_record[16] ^= 0xFF
        with self.assertRaises(ValueError):
            unpack_record(bytes(damaged_record))

    # Invalid record size
    def test_invalid_record_size(self):
        invalid_record = b"\x00" * 31
        with self.assertRaises(ValueError):
            unpack_record(invalid_record)


if __name__ == "__main__":
    unittest.main()
