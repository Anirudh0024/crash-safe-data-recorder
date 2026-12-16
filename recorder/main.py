import argparse
import time

from recorder.ring_buffer import RingBuffer
from recorder.sensors import Sensor, SequenceCounter
from recorder.writer import Writer


def parse_arguments():

    parser = argparse.ArgumentParser(description="Crash-Safe Data Recorder")

    parser.add_argument("--out", required=True, help="Output binary log file")

    parser.add_argument(
        "--duration", type=float, default=None, help="Recording duration in seconds"
    )

    parser.add_argument("--buffer", type=int, default=1024, help="Ring buffer capacity")

    parser.add_argument(
        "--slow-disk-ms",
        type=float,
        default=0,
        help="Artificial delay after each disk write",
    )

    args = parser.parse_args()

    if args.duration is not None and args.duration < 0:
        parser.error("--duration cannot be negative")

    if args.buffer <= 0:
        parser.error("--buffer must be positive")

    if args.slow_disk_ms < 0:
        parser.error("--slow-disk-ms cannot be negative")

    return args


def main():

    args = parse_arguments()

    # Create shared components
    ring_buffer = RingBuffer(args.buffer)
    sequence_counter = SequenceCounter()

    # Recorder start time in nanoseconds
    start_time = time.monotonic_ns()

    # Create writer
    writer = Writer(ring_buffer, args.out, args.slow_disk_ms)

    # Create three sensors
    sensors = [
        Sensor(1, 100, ring_buffer, start_time, sequence_counter),
        Sensor(2, 10, ring_buffer, start_time, sequence_counter),
        Sensor(3, 1, ring_buffer, start_time, sequence_counter),
    ]

    print("Starting Crash-Safe Data Recorder")
    print(f"Output file: {args.out}")
    print(f"Buffer capacity: {args.buffer}")

    try:

        # Start writer first
        writer.start()

        # Start all sensors
        for sensor in sensors:
            sensor.start()

        recording_start = time.monotonic()
        last_status = recording_start

        while True:

            current_time = time.monotonic()
            elapsed = current_time - recording_start

            # Stop when requested duration is reached
            if args.duration is not None and elapsed >= args.duration:
                break

            # Print status every second
            if current_time - last_status >= 1:

                stats = ring_buffer.get_stats()

                print(
                    f"Records written: {writer.records_written} | "
                    f"Dropped: {stats['dropped']} | "
                    f"Buffer fill: {stats['count']}/{stats['capacity']}"
                )

                last_status = current_time

            time.sleep(0.05)

    except KeyboardInterrupt:

        print("\nCtrl+C received. Shutting down gracefully...")

    finally:

        # Stop all sensor threads
        for sensor in sensors:
            sensor.stop()

        # Wait for all sensors to finish
        for sensor in sensors:
            sensor.join()

        # Close buffer after producers have stopped
        ring_buffer.close()

        # Writer drains remaining records and exits
        writer.join()

        stats = ring_buffer.get_stats()

        print("\nRecording stopped.")
        print(f"Total records written: {writer.records_written}")
        print(f"Total records dropped: {stats['dropped']}")
        print(f"Remaining buffer records: {stats['count']}")
        print(f"Log file: {args.out}")


if __name__ == "__main__":
    main()
