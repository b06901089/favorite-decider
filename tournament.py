from __future__ import annotations
import random


ROUND_LABELS = [
    (2,    2,   "Final"),
    (3,    4,   "Semi Final"),
    (5,    8,   "Quarter Final"),
    (9,    16,  "Round 16"),
    (17,   32,  "Round 32"),
    (33,   64,  "Round 64"),
    (65,   128, "Round 128"),
    (129,  256, "Round 256"),
    (257,  512, "Round 512"),
    (513, 1024, "Round 1024"),
]


def get_round_label(count: int) -> str:
    for low, high, label in ROUND_LABELS:
        if low <= count <= high:
            return label
    return f"Round {count}"


class Tournament:
    def __init__(self, image_paths: list[str]):
        if len(image_paths) < 2:
            raise ValueError("Need at least 2 images.")
        if len(image_paths) > 1024:
            raise ValueError("Maximum 1024 images.")

        self.contestants = list(image_paths)
        random.shuffle(self.contestants)

        self._round_winners: list[str] = []
        self._match_index = 0
        self._bye: str | None = None  # image that auto-advances this round

        self._prepare_round()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _prepare_round(self):
        """Set up pairs for the current round."""
        pool = self.contestants
        if len(pool) % 2 == 1:
            # Last image gets a bye
            self._bye = pool[-1]
            self._pairs = list(zip(pool[:-1:2], pool[1:-1:2]))
        else:
            self._bye = None
            self._pairs = list(zip(pool[::2], pool[1::2]))

        self._match_index = 0
        self._round_winners = []
        if self._bye:
            self._round_winners.append(self._bye)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def round_label(self) -> str:
        return get_round_label(len(self.contestants))

    @property
    def total_matches(self) -> int:
        return len(self._pairs)

    @property
    def current_match_number(self) -> int:
        return self._match_index + 1

    @property
    def is_round_over(self) -> bool:
        return self._match_index >= len(self._pairs)

    @property
    def is_finished(self) -> bool:
        return len(self.contestants) == 1

    @property
    def winner(self) -> str | None:
        if self.is_finished:
            return self.contestants[0]
        return None

    def current_pair(self) -> tuple[str, str]:
        """Return the two images for the current match."""
        if self.is_round_over:
            raise RuntimeError("Round is over; call advance_round() first.")
        return self._pairs[self._match_index]

    def pick(self, winner: str):
        """Record the winner of the current match and advance."""
        if self.is_round_over:
            raise RuntimeError("Round is over; call advance_round() first.")
        self._round_winners.append(winner)
        self._match_index += 1

    def advance_round(self):
        """Move to the next round using this round's winners."""
        if not self.is_round_over:
            raise RuntimeError("Current round is not finished yet.")
        self.contestants = self._round_winners
        if not self.is_finished:
            self._prepare_round()
