"""Stand-ins for what the quick tests do not have."""


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


class FakeHost:
    def __init__(self, name, broken=False):
        self.name, self.id = name, f"id of {name}"

    def identity(self):
        return self.id
