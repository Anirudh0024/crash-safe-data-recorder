import argparse

from reader.reader import verify_log, dump_log


def main():

    parser = argparse.ArgumentParser(description="Crash-Safe Data Recorder Reader")

    subparsers = parser.add_subparsers(dest="command", required=True)

    # VERIFY command
    verify_parser = subparsers.add_parser("verify", help="Verify a binary log file")

    verify_parser.add_argument("path")

    # DUMP command
    dump_parser = subparsers.add_parser("dump", help="Dump records in readable format")

    dump_parser.add_argument("path")

    dump_parser.add_argument("--sensor", choices=["imu", "gps", "battery"])

    dump_parser.add_argument("--from", dest="from_sec", type=float)

    dump_parser.add_argument("--to", dest="to_sec", type=float)

    args = parser.parse_args()

    try:

        if args.command == "verify":

            result = verify_log(args.path)

            print("\nLog Verification Report")
            print("-----------------------")

            for key, value in result.items():
                print(f"{key}: {value}")

        elif args.command == "dump":

            dump_log(
                args.path,
                sensor=args.sensor,
                from_sec=args.from_sec,
                to_sec=args.to_sec,
            )

    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
