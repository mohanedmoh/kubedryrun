"""Stand-ins for what the quick tests do not have."""

import re
from pathlib import Path

# Two real certificates, from the list that the engine has anyway
LIST = Path("/etc/ssl/certs/ca-certificates.crt").read_text()
COMPANY, PARTNER, *_ = re.findall("^-----BEGIN CERTIFICATE-----$.*?^-----END CERTIFICATE-----$\n", LIST, re.M | re.S)


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


class FakeHost:
    def __init__(self, name, broken=False):
        self.name, self.id = name, f"id of {name}"

    def identity(self):
        return self.id
