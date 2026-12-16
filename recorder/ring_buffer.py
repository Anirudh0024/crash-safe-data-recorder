import threading


class RingBuffer:
    def __init__(self, capacity):
        if capacity <= 0:
            raise ValueError("Capacity must be positive")

        self.capacity = capacity

        self.buffer = [None] * capacity

        self.head = 0
        self.tail = 0
        self.count = 0
        self.dropped = 0
        self.closed = False

        self.condition = threading.Condition()

    def put(self, item):
        return self.put_factory(lambda: item)

    def put_factory(self, factory):
        with self.condition:
            if self.closed:
                return False

            if self.count == self.capacity:
                self.dropped += 1
                return False

            item = factory()
            self.buffer[self.tail] = item
            self.tail = (self.tail + 1) % self.capacity
            self.count += 1
            self.condition.notify()
            return True

    def get(self):
        with self.condition:
            while self.count == 0 and not self.closed:
                self.condition.wait()
            if self.count == 0 and self.closed:
                return None
            item = self.buffer[self.head]
            self.buffer[self.head] = None
            self.head = (self.head + 1) % self.capacity
            self.count -= 1
            return item

    def close(self):
        with self.condition:
            self.closed = True
            self.condition.notify_all()

    def get_stats(self):
        with self.condition:
            return {
                "count": self.count,
                "capacity": self.capacity,
                "dropped": self.dropped,
            }
