# Crash-Safe Data Recorder

A small Python project that simulates three sensors and stores their readings in a binary log file. I built this to understand threads, synchronization, file handling, CRC validation and crash recovery.

## Environment

- OS: macOS (Apple Silicon)
- Python: 3.14.7
- Libraries: Python standard library only

## Project structure

```text
recorder/       Sensor threads, ring buffer and writer
reader/         Log verification and record dumping
tests/          Unit tests
crash_test.py   Automated crash testing
```

## Run the project

No external packages are required.

Start the recorder:

```bash
python3 -m recorder.main --out flight.log
```

Run for a fixed duration:

```bash
python3 -m recorder.main --out flight.log --duration 5 --buffer 1024
```

Simulate a slow disk:

```bash
python3 -m recorder.main --out flight.log --duration 5 --slow-disk-ms 50
```

Verify a log:

```bash
python3 -m reader.main verify flight.log
```

Dump records:

```bash
python3 -m reader.main dump flight.log
python3 -m reader.main dump flight.log --sensor imu
python3 -m reader.main dump flight.log --from 1 --to 3
```

Run unit tests:

```bash
python3 -m unittest discover -v
```

## Crash test

Command:

```bash
python3 crash_test.py
```

One complete test run:

```text
Starting Crash-Safe Data Recorder Crash Test
Total iterations: 10

========== ITERATION 1 ==========
Recorder running for 4.11 seconds...
Killing recorder forcefully...
Valid records: 364
Corrupt records: 0
Sequence gaps: 0
Leftover bytes: 0
ITERATION 1: PASS

========== ITERATION 2 ==========
Recorder running for 3.58 seconds...
Killing recorder forcefully...
Valid records: 327
Corrupt records: 0
Sequence gaps: 0
Leftover bytes: 0
ITERATION 2: PASS

========== ITERATION 3 ==========
Recorder running for 4.74 seconds...
Killing recorder forcefully...
Valid records: 425
Corrupt records: 0
Sequence gaps: 0
Leftover bytes: 0
ITERATION 3: PASS

========== ITERATION 4 ==========
Recorder running for 2.67 seconds...
Killing recorder forcefully...
Valid records: 237
Corrupt records: 0
Sequence gaps: 0
Leftover bytes: 0
ITERATION 4: PASS

========== ITERATION 5 ==========
Recorder running for 3.91 seconds...
Killing recorder forcefully...
Valid records: 350
Corrupt records: 0
Sequence gaps: 0
Leftover bytes: 0
ITERATION 5: PASS

========== ITERATION 6 ==========
Recorder running for 4.85 seconds...
Killing recorder forcefully...
Valid records: 439
Corrupt records: 0
Sequence gaps: 0
Leftover bytes: 0
ITERATION 6: PASS

========== ITERATION 7 ==========
Recorder running for 4.57 seconds...
Killing recorder forcefully...
Valid records: 412
Corrupt records: 0
Sequence gaps: 0
Leftover bytes: 0
ITERATION 7: PASS

========== ITERATION 8 ==========
Recorder running for 4.86 seconds...
Killing recorder forcefully...
Valid records: 437
Corrupt records: 0
Sequence gaps: 0
Leftover bytes: 0
ITERATION 8: PASS

========== ITERATION 9 ==========
Recorder running for 2.04 seconds...
Killing recorder forcefully...
Valid records: 182
Corrupt records: 0
Sequence gaps: 0
Leftover bytes: 0
ITERATION 9: PASS

========== ITERATION 10 ==========
Recorder running for 2.59 seconds...
Killing recorder forcefully...
Valid records: 230
Corrupt records: 0
Sequence gaps: 0
Leftover bytes: 0
ITERATION 10: PASS

========== FINAL SUMMARY ==========
Total iterations: 10
Passed: 10
Failed: 0
OVERALL RESULT: PASS
```

## Design questions

**1. Where do you assign `seq` and `timestamp_us`? Why are they ordered across three threads?**

I assign both values through the shared `SequenceCounter` in `recorder/sensors.py`. It uses a lock so two sensor threads cannot allocate sequence numbers at the same time. The timestamp is also adjusted to remain strictly increasing. The reading gets its sequence number only when the ring buffer accepts it.

**2. Why drop new readings when the buffer is full instead of blocking the sensor? When would blocking be better?**

I drop the new reading because the sensors should continue running at their configured rates instead of waiting for the writer. Blocking could delay time-sensitive sensor readings and affect the other producers. Blocking would make more sense in a system where every event must be preserved and the producer can safely wait.

**3. After `kill -9`, how much data can be lost? What about a sudden power cut?**

With `kill -9`, data still in Python's user-space file buffer can be lost because the process stops immediately. Data already passed to the OS page cache normally remains there even after the process is killed. A sudden power cut can also lose data still waiting in the OS page cache because the operating system itself stops. This is why the writer periodically calls `flush()` and `fsync()`.

**4. How does the reader distinguish a half-written last record from corruption in the middle?**

Every record has a fixed size of 32 bytes. If the file size is not divisible by 32, the remaining bytes are reported as leftover bytes at the end. For complete records, the reader checks the magic value and CRC. If a record in the middle is corrupted, it skips that record and continues reading the next slot.

**5. Describe one real bug you encountered and how you found it.**

During testing, I reused an existing log file for a new recorder run. The writer opened files in append mode, but the sequence counter started again from zero. When I checked the file, I found a sequence mismatch at record index 96. I realised that the new records were being appended after old records. I repeated the test with a fresh log file, which fixed the issue.
