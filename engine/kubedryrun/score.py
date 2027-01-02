"""The score of a whole exam. With exact fractions, so 66% is never missed by a rounding error."""

from dataclasses import dataclass
from fractions import Fraction

from .exams import Domain, Exam


@dataclass(frozen=True)
class Share:
    """What a domain adds to the score: how much of it is solved, from 0 to 1, times its weight in percent."""

    domain: Domain
    weight: Fraction
    low: Fraction
    high: Fraction  # more than `low` if a task has no grade


class Verdict:
    """What a score from `low` to `high` means. They differ if a task has no grade."""

    @property
    def passed(self) -> bool | None:
        """None if it depends on tasks without a grade."""
        low, high = self.low >= self.pass_mark, self.high >= self.pass_mark
        return low if low == high else None

    @property
    def text(self) -> str:
        """Rounded down, so nobody reads 66% and has still failed."""
        low, high = int(self.low), int(self.high)
        return f"{low}%" if self.low == self.high else f"{low} to {high}%"


@dataclass(frozen=True)
class Score(Verdict):
    shares: list[Share]
    missing: list[Domain]  # they had no task in this exam
    pass_mark: int

    @property
    def low(self) -> Fraction:
        return sum((share.low * share.weight for share in self.shares), Fraction())

    @property
    def high(self) -> Fraction:
        return sum((share.high * share.weight for share in self.shares), Fraction())


def score(exam: Exam, tasks: list[tuple[str, Fraction | None]]) -> Score:
    """Each task is given as its domain and the solved part from 0 to 1, or None if it has no grade."""
    solved = {key: [part for domain, part in tasks if domain == key] for key in exam.domains}
    present = [domain for key, domain in exam.domains.items() if solved[key]]
    total = sum(domain.weight for domain in present)
    shares = []
    for domain in present:
        parts = solved[domain.key]
        low = sum((part or Fraction() for part in parts), Fraction()) / len(parts)
        high = low + Fraction(parts.count(None), len(parts))
        shares.append(Share(domain, Fraction(domain.weight * 100, total), low, high))
    return Score(shares, [domain for domain in exam.domains.values() if not solved[domain.key]], exam.pass_mark)
