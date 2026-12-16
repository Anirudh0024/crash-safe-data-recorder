import struct
import zlib

MAGIC = 0xDA7A

SENSOR_IMU = 1
SENSOR_GPS = 2
SENSOR_BATTERY = 3

RECORD_FORMAT = "<HBBIQ3f"
CRC_FORMAT = "<I"
RECORD_SIZE = 32


def pack_record(sensor_id, seq, timestamp_us, values):
    # converting sensor information into 32-byte binary record

    payload = struct.pack(
        RECORD_FORMAT, MAGIC, sensor_id, 0, seq, timestamp_us, *values
    )

    checksum = zlib.crc32(payload) & 0xFFFFFFFF
    crc_bytes = struct.pack(CRC_FORMAT, checksum)

    record = payload + crc_bytes
    return record


def unpack_record(record):
    # converting  32-bytebinary record back nto python values

    if len(record) != RECORD_SIZE:
        raise ValueError("Invalid record size")

    payload = record[:28]
    stored_crc_bytes = record[28:32]

    stored_crc = struct.unpack(CRC_FORMAT, stored_crc_bytes)[0]

    calculated_crc = zlib.crc32(payload) & 0xFFFFFFFF

    if stored_crc != calculated_crc:
        raise ValueError("CRC mismatch: corrupted record")

    fields = struct.unpack(RECORD_FORMAT, payload)

    magic = fields[0]
    sensor_id = fields[1]
    reserved = fields[2]
    seq = fields[3]
    timestamp_us = fields[4]
    values = fields[5:8]

    if magic != MAGIC:
        raise ValueError("Invalid magic number")

    if sensor_id not in (SENSOR_IMU, SENSOR_GPS, SENSOR_BATTERY):
        raise ValueError("Invalid sensor ID")

    if reserved != 0:
        raise ValueError("Reserved field must be zero")

    return {
        "sensor_id": sensor_id,
        "seq": seq,
        "timestamp_us": timestamp_us,
        "values": values,
    }
