"""Модуль для подсчёта очков в боулинге."""


class BowlingGame:
    """Класс, отслеживающий счёт игры в боулинг.

    Игра состоит из 10 фреймов. В каждом фрейме игрок бросает шар один или
    два раза, сбивая кегли. В десятом фрейме при страйке или спэре
    предоставляются дополнительные броски.
    """

    def __init__(self) -> None:
        """Инициализирует новую игру."""
        self._rolls: list[int] = []
        self._frame: int = 1
        self._roll_in_frame: int = 0
        self._pins_standing: int = 10
        self._game_over: bool = False
        self._first_roll_was_strike: bool = False

    def roll(self, pins: int) -> None:
        """Регистрирует бросок шара.

        Args:
            pins: Количество сбитых кеглей.

        Raises:
            ValueError: Если игра уже завершена, количество кеглей
                отрицательное, превышает 10 или больше, чем кеглей
                осталось стоять.
        """
        if self._game_over:
            raise ValueError("Нельзя делать бросок после завершения игры")
        if not 0 <= pins <= 10:
            raise ValueError(
                "Количество сбитых кеглей должно быть в диапазоне от 0 до 10"
            )
        if pins > self._pins_standing:
            raise ValueError(
                "Нельзя сбить больше кеглей, чем осталось стоять"
            )

        self._rolls.append(pins)

        if self._frame < 10:
            if self._roll_in_frame == 0:
                if pins == 10:
                    self._frame += 1
                    self._roll_in_frame = 0
                    self._pins_standing = 10
                else:
                    self._roll_in_frame = 1
                    self._pins_standing -= pins
            else:
                self._frame += 1
                self._roll_in_frame = 0
                self._pins_standing = 10
        else:
            if self._roll_in_frame == 0:
                if pins == 10:
                    self._first_roll_was_strike = True
                    self._pins_standing = 10
                    self._roll_in_frame = 1
                else:
                    self._first_roll_was_strike = False
                    self._pins_standing -= pins
                    self._roll_in_frame = 1
            elif self._roll_in_frame == 1:
                if self._first_roll_was_strike:
                    if pins == 10:
                        self._pins_standing = 10
                    else:
                        self._pins_standing -= pins
                    self._roll_in_frame = 2
                else:
                    if self._pins_standing - pins == 0:
                        self._pins_standing = 10
                        self._roll_in_frame = 2
                    else:
                        self._game_over = True
            else:
                if self._pins_standing == 10:
                    if pins == 10:
                        self._pins_standing = 10
                    else:
                        self._pins_standing -= pins
                else:
                    self._pins_standing -= pins
                self._game_over = True

    def score(self) -> int:
        """Возвращает итоговый счёт игры.

        Returns:
            int: Суммарное количество очков.

        Raises:
            ValueError: Если игра ещё не завершена.
        """
        if not self._game_over:
            raise ValueError("Нельзя получить счёт до завершения игры")

        total: int = 0
        roll_idx: int = 0
        for frame in range(1, 11):
            if frame < 10:
                if self._rolls[roll_idx] == 10:
                    total += 10 + self._rolls[roll_idx + 1] + self._rolls[roll_idx + 2]
                    roll_idx += 1
                elif self._rolls[roll_idx] + self._rolls[roll_idx + 1] == 10:
                    total += 10 + self._rolls[roll_idx + 2]
                    roll_idx += 2
                else:
                    total += self._rolls[roll_idx] + self._rolls[roll_idx + 1]
                    roll_idx += 2
            else:
                total += sum(self._rolls[roll_idx:])
        return total