class BowlingGame:
    def __init__(self):
        self.rolls = []
        self.frame = 1
        self.roll_in_frame = 0
        self.pins_remaining = 10
        self.game_over = False

    def roll(self, pins: int) -> None:
        """
        Регистрирует бросок. 
        :param pins: Количество сбитых кеглей (от 0 до 10).
        """
        if pins < 0 or pins > 10:
            raise ValueError("Некорректное количество кеглей. Значение должно быть от 0 до 10.")
        
        if self.game_over:
            raise ValueError("Игра завершена. Нельзя совершать броски после окончания игры.")
            
        if pins > self.pins_remaining:
            raise ValueError("Нельзя сбить больше кеглей, чем осталось на дорожке.")

        self.rolls.append(pins)
        self.pins_remaining -= pins
        self.roll_in_frame += 1

        # Логика завершения фрейма
        if self.frame < 10:
            # Фрейм завершен, если сделано 2 броска или выбит страйк (10 кеглей)
            if self.roll_in_frame == 2 or pins == 10:
                self.frame += 1
                self.roll_in_frame = 0
                self.pins_remaining = 10
        else:
            # Специальная логика для 10-го фрейма
            if self.roll_in_frame == 1:
                if pins == 10:
                    # Страйк в первом броске 10-го фрейма: кегли восстанавливаются
                    self.pins_remaining = 10
            elif self.roll_in_frame == 2:
                if self.pins_remaining == 0:
                    # Страйк или spare: кегли восстанавливаются для третьего (fill) броска
                    self.pins_remaining = 10
                else:
                    # Открытый фрейм: игра завершена
                    self.game_over = True
            elif self.roll_in_frame == 3:
                # Третий бросок всегда завершает игру
                self.game_over = True

    def score(self) -> int:
        """
        Возвращает итоговый счет игры.
        :return: Общая сумма очков.
        """
        if not self.game_over:
            raise ValueError("Невозможно подсчитать счет: игра еще не завершена.")

        total_score = 0
        roll_index = 0

        for _ in range(10):
            # Проверка на страйк
            if self.rolls[roll_index] == 10:
                total_score += 10 + self.rolls[roll_index + 1] + self.rolls[roll_index + 2]
                roll_index += 1
            # Проверка на spare
            elif self.rolls[roll_index] + self.rolls[roll_index + 1] == 10:
                total_score += 10 + self.rolls[roll_index + 2]
                roll_index += 2
            # Открытый фрейм
            else:
                total_score += self.rolls[roll_index] + self.rolls[roll_index + 1]
                roll_index += 2

        return total_score