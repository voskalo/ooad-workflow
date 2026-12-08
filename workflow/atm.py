"""Chain of Responsibility: each tray hands out what it can and passes the rest to the next tray."""

from __future__ import annotations


class AtmError(Exception):
    pass


class InsufficientFundsError(AtmError):
    """The ATM holds less money than requested."""


class CannotDispenseError(AtmError):
    """There is enough money, but the amount cannot be made from the notes left."""


class Tray:
    """One handler of the chain: notes of a single denomination."""

    def __init__(self, denomination: int, count: int):
        if denomination <= 0 or count < 0:
            raise ValueError("denomination must be positive and count non-negative")
        self.denomination = denomination
        self.count = count
        self.next: Tray | None = None

    def set_next(self, tray: Tray) -> Tray:
        """Link the next handler and return it (so that a.set_next(b).set_next(c) works)."""
        self.next = tray
        return tray

    def plan(self, amount: int) -> dict[int, int]:
        """Return {denomination: notes} for ``amount`` without touching the counts.

        Take what you can from this tray and pass the rest to ``self.next``.
        Raise CannotDispenseError if the chain cannot make the amount.

        Greedy first (as many of our own notes as possible); if the rest of the chain cannot make
        what is left, back off one note at a time and ask the chain again.
        """
        if amount == 0:
            return {}
        most = min(self.count, amount // self.denomination)
        for take in range(most, -1, -1):
            rest = amount - take * self.denomination
            mine = {self.denomination: take} if take else {}
            if rest == 0:
                return mine
            if self.next is None:
                continue
            try:
                return mine | self.next.plan(rest)
            except CannotDispenseError:
                continue
        raise CannotDispenseError(f"cannot make {amount} from {self.denomination} and smaller notes")


class ATM:
    """Builds the chain of trays, largest denomination first.

    withdraw() is all or nothing: on any error no note leaves the ATM.
    """

    def __init__(self, cash: dict[int, int]):
        self._trays = [Tray(d, n) for d, n in sorted(cash.items(), reverse=True)]
        for current, following in zip(self._trays, self._trays[1:]):
            current.set_next(following)
        self._head = self._trays[0] if self._trays else None

    @property
    def balance(self) -> int:
        return sum(t.denomination * t.count for t in self._trays)

    def notes(self) -> dict[int, int]:
        return {t.denomination: t.count for t in self._trays}

    def withdraw(self, amount: int) -> dict[int, int]:
        if amount <= 0:
            raise ValueError("amount must be positive")
        if amount > self.balance:
            raise InsufficientFundsError(f"requested {amount}, the ATM holds {self.balance}")
        if self._head is None:
            raise CannotDispenseError(f"cannot make {amount}: the ATM has no trays")
        plan = self._head.plan(amount)  # raises before any note is taken out
        for tray in self._trays:
            tray.count -= plan.get(tray.denomination, 0)
        return plan
