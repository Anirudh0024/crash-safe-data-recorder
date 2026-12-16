import unittest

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


if __name__ == "__main__":
    unittest.main()
