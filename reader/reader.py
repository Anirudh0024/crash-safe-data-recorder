import os

from recorder.record_format import unpack_record, RECORD_SIZE

SENSOR_NAMES = {1: "IMU", 2: "GPS", 3: "BATTERY"}


# --------------------------------
# 1. VERIFY LOG FILE
# --------------------------------


def verify_log(path):

    file_size = os.path.getsize(path)

    total_slots = file_size // RECORD_SIZE
    leftover_bytes = file_size % RECORD_SIZE

    valid_records = 0
    corrupt_records = 0
    sequence_gaps = 0

    first_seq = None
    last_seq = None
    previous_seq = None

    with open(path, "rb") as file:

        for _ in range(total_slots):

            data = file.read(RECORD_SIZE)

            try:
                record = unpack_record(data)

            except ValueError:
                corrupt_records += 1
                continue

            valid_records += 1

            seq = record["seq"]

            if first_seq is None:
                first_seq = seq

            if previous_seq is not None and seq > previous_seq + 1:
                sequence_gaps += seq - previous_seq - 1

            previous_seq = seq
            last_seq = seq

    return {
        "valid_records": valid_records,
        "corrupt_records": corrupt_records,
        "leftover_bytes": leftover_bytes,
        "first_seq": first_seq,
        "last_seq": last_seq,
        "sequence_gaps": sequence_gaps,
    }


# --------------------------------
# 2. READ RECORD AT INDEX
# --------------------------------


def read_record_at(file, index):

    file.seek(index * RECORD_SIZE)

    data = file.read(RECORD_SIZE)

    if len(data) != RECORD_SIZE:
        return None

    try:
        return unpack_record(data)

    except ValueError:
        return None


# --------------------------------
# 3. BINARY SEARCH
# --------------------------------


def find_start_index(file, total_slots, target_us):

    low = 0
    high = total_slots - 1

    result = total_slots

    while low <= high:

        mid = (low + high) // 2

        record = read_record_at(file, mid)

        # Handle corrupted middle record
        if record is None:

            left = mid - 1
            right = mid + 1

            record = None
            valid_index = None

            while left >= low or right <= high:

                if right <= high:

                    candidate = read_record_at(file, right)

                    if candidate is not None:
                        record = candidate
                        valid_index = right
                        break

                    right += 1

                if left >= low:

                    candidate = read_record_at(file, left)

                    if candidate is not None:
                        record = candidate
                        valid_index = left
                        break

                    left -= 1

            if record is None:
                break

            mid = valid_index

        if record["timestamp_us"] >= target_us:

            result = mid
            high = mid - 1

        else:

            low = mid + 1

    return result


# --------------------------------
# 4. DUMP LOG FILE
# --------------------------------


def dump_log(path, sensor=None, from_sec=None, to_sec=None):

    sensor_ids = {"imu": 1, "gps": 2, "battery": 3}

    if sensor is not None and sensor not in sensor_ids:
        raise ValueError("Invalid sensor name")

    if from_sec is not None and from_sec < 0:
        raise ValueError("from_sec cannot be negative")

    if to_sec is not None and to_sec < 0:
        raise ValueError("to_sec cannot be negative")

    if from_sec is not None and to_sec is not None and from_sec > to_sec:
        raise ValueError("from_sec cannot be greater than to_sec")

    with open(path, "rb") as file:

        file_size = os.path.getsize(path)

        total_slots = file_size // RECORD_SIZE

        # Find starting record using binary search
        if from_sec is not None:

            target_us = int(from_sec * 1_000_000)

            start_index = find_start_index(file, total_slots, target_us)

        else:

            start_index = 0

        # Convert end time to microseconds
        to_us = None

        if to_sec is not None:
            to_us = int(to_sec * 1_000_000)

        # Read records
        for index in range(start_index, total_slots):

            record = read_record_at(file, index)

            if record is None:
                continue

            timestamp = record["timestamp_us"]

            # Apply end-time filter
            if to_us is not None and timestamp > to_us:
                break

            # Apply start-time filter
            if from_sec is not None:
                if timestamp < from_sec * 1_000_000:
                    continue

            # Apply sensor filter
            if sensor is not None:

                if record["sensor_id"] != sensor_ids[sensor]:
                    continue

            sensor_name = SENSOR_NAMES[record["sensor_id"]]

            print(
                f"Seq: {record['seq']} | "
                f"Sensor: {sensor_name} | "
                f"Time: {timestamp / 1_000_000:.6f}s | "
                f"Values: {record['values']}"
            )
