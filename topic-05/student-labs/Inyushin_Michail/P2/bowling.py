"""
Score a bowling game.

The game consists of 10 frames. A frame is composed of one or two ball throws
with 10 pins standing at frame initialization.
"""


class BowlingGame:
    """
    Keeps track of the score of a bowling game.

    Attributes:
        _rolls: list of all rolls in the game.
        _current_frame: current frame number (1-10).
        _rolls_in_frame: number of rolls made in the current frame.
        _pins_up: number of pins currently standing.
        _game_over: whether the game has ended.
    """

    def __init__(self) -> None:
        """Initialize a new bowling game."""
        self._rolls: list[int] = []
        self._current_frame: int = 1
        self._rolls_in_frame: int = 0
        self._pins_up: int = 10
        self._game_over: bool = False

    def roll(self, pins: int) -> None:
        """
        Record a roll.

        Args:
            pins: number of pins knocked down.

        Raises:
            ValueError: if pins is not an integer, out of range [0, 10],
                        knocks down more pins than standing,
                        or the game is already over.
        """
        if self._game_over:
            raise ValueError("Cannot roll after the game is over")
        if not isinstance(pins, int) or isinstance(pins, bool):
            raise ValueError("Pins must be an integer")
        if pins < 0 or pins > 10:
            raise ValueError("Pins must be between 0 and 10")

        if self._current_frame < 10:
            # Frames 1-9
            if pins > self._pins_up:
                raise ValueError("Cannot knock down more pins than are standing")
            self._rolls.append(pins)
            self._pins_up -= pins
            self._rolls_in_frame += 1

            if self._pins_up == 0 or self._rolls_in_frame == 2:
                self._current_frame += 1
                self._rolls_in_frame = 0
                self._pins_up = 10
        else:
            # Frame 10
            self._rolls.append(pins)

            if self._rolls_in_frame == 0:
                self._pins_up -= pins
                self._rolls_in_frame += 1
                if self._pins_up == 0:
                    self._pins_up = 10
            elif self._rolls_in_frame == 1:
                if pins > self._pins_up:
                    raise ValueError("Cannot knock down more pins than are standing")
                self._pins_up -= pins
                self._rolls_in_frame += 1
                if self._pins_up == 0:
                    self._pins_up = 10
                else:
                    self._game_over = True
            elif self._rolls_in_frame == 2:
                if pins > self._pins_up:
                    raise ValueError("Cannot knock down more pins than are standing")
                self._rolls_in_frame += 1
                self._game_over = True

    def score(self) -> int:
        """
        Calculate and return the total score.

        Returns:
            Total score for the game.

        Raises:
            ValueError: if the game is not over yet.
        """
        if not self._game_over:
            raise ValueError("Game is not over yet")

        total: int = 0
        roll_idx: int = 0

        for frame in range(1, 11):
            if frame < 10:
                if self._rolls[roll_idx] == 10:
                    total += 10 + self._rolls[roll_idx + 1] + self._rolls[roll_idx + 2]
                    roll_idx += 1
                else:
                    total += self._rolls[roll_idx] + self._rolls[roll_idx + 1]
                    if self._rolls[roll_idx] + self._rolls[roll_idx + 1] == 10:
                        total += self._rolls[roll_idx + 2]
                    roll_idx += 2
            else:
                while roll_idx < len(self._rolls):
                    total += self._rolls[roll_idx]
                    roll_idx += 1

        return total