import unittest
import threading
import time

from recorder.ring_buffer import RingBuffer


class TestRingBuffer(unittest.TestCase):

    def test_insert_and_remove(self):
        rb = RingBuffer(3)

        self.assertTrue(rb.put("A"))
        self.assertTrue(rb.put("B"))

        self.assertEqual(rb.get(), "A")
        self.assertEqual(rb.get(), "B")

    def test_full_buffer_drops_new_item(self):
        rb = RingBuffer(2)

        self.assertTrue(rb.put("A"))
        self.assertTrue(rb.put("B"))

        self.assertFalse(rb.put("C"))

        self.assertEqual(rb.get_stats()["dropped"], 1)

        self.assertEqual(rb.get(), "A")
        self.assertEqual(rb.get(), "B")

    def test_wraparound(self):
        rb = RingBuffer(3)

        rb.put("A")
        rb.put("B")
        rb.put("C")

        self.assertEqual(rb.get(), "A")
        self.assertEqual(rb.get(), "B")

        rb.put("D")
        rb.put("E")

        self.assertEqual(rb.get(), "C")
        self.assertEqual(rb.get(), "D")
        self.assertEqual(rb.get(), "E")

    def test_close_and_drain(self):
        rb = RingBuffer(3)

        rb.put("A")
        rb.put("B")

        rb.close()

        self.assertEqual(rb.get(), "A")
        self.assertEqual(rb.get(), "B")
        self.assertIsNone(rb.get())

    def test_consumer_waits_for_producer(self):
        rb = RingBuffer(2)

        result = []
        consumer_started = threading.Event()

        def consumer():
            consumer_started.set()
            item = rb.get()
            result.append(item)

        thread = threading.Thread(target=consumer)
        thread.start()

        self.assertTrue(consumer_started.wait(timeout=2))

        rb.put("sensor_data")

        thread.join(timeout=2)

        self.assertFalse(thread.is_alive())
        self.assertEqual(result, ["sensor_data"])

    def test_get_timeout(self):

        rb = RingBuffer(5)

        start = time.monotonic()

        result = rb.get(timeout=0.1)

        elapsed = time.monotonic() - start

        self.assertEqual(result, "TIMEOUT")
        self.assertGreaterEqual(elapsed, 0.09)
        self.assertLess(elapsed, 0.5)


if __name__ == "__main__":
    unittest.main()
