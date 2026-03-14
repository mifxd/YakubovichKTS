import random


class YakubovichEngine:
    def __init__(self):
        # Добавили новые числовые сектора для баланса
        self.sectors = [
            "500", "БАНКРОТ", "100", "СТЕЛС", "300", "ИНВЕСТ",
            "200", "+", "400", "НАЛОГ", "150", "СДВИГ", "350", "КОММУНИЗМ",
            "250", "ДОЛЖОК", "450", "0", "50", "550", "600"
        ]

        # Настраиваем веса (чем больше число, тем чаще выпадает сектор)
        # Стандартный вес — 10. Опасные/козырные — 2-4.
        self.weights = [
            10,  # 500
            2,  # БАНКРОТ (редко)
            12,  # 100
            5,  # СТЕЛС
            10,  # 300
            4,  # ИНВЕСТ (редко)
            12,  # 200
            6,  # + (Плюс)
            10,  # 400
            4,  # НАЛОГ (редко)
            12,  # 150
            5,  # СДВИГ
            10,  # 350
            3,  # КОММУНИЗМ (очень редко)
            10,  # 250
            3,  # ДОЛЖОК (очень редко)
            8,  # 450
            7,  # 0
            15,  # 50 (очень часто)
            6,  # 550
            5  # 600
        ]

    def shuffle_list(self, list_: list) -> list:
        shuffled = list(list_)
        random.shuffle(shuffled)
        return shuffled

    def setup_word_mask(self, word: str) -> str:
        return '*' * len(word)

    def update_mask(self, word: str, letter: str, mask: str) -> str:
        new_mask = list(mask)
        for i in range(len(word)):
            if word[i] == letter:
                new_mask[i] = letter

        return ''.join(new_mask)

    def update_mask_by_index(self, word: str, index: int, mask: str) -> str:
        new_mask = list(mask)
        if 0 <= index < len(word):
            new_mask[index] = word[index]

        return ''.join(new_mask)

    def spin(self) -> dict:
        indices = list(range(len(self.sectors)))
        win_index = random.choices(indices, weights=self.weights, k=1)[0]

        return {
            "win_index": win_index,
            "value": self.sectors[win_index]
        }

    def get_scores_list(self, players) -> list:
        return [p.score for p in players]

    def get_average_score(self, players) -> int:
        if not players:
            return 0

        players_scores = [p.score for p in players]
        average = sum(players_scores) // len(players)
        return average

    def get_sum_of_scores(self, players) -> int:
        players_scores = [p.score for p in players]
        return sum(players_scores)

    def decrease_score_by_tax(self, score):
        return max(0, int(score * 0.9))

    def get_random_value_invest_effect(self):
        return random.randint(1, 500)

engine = YakubovichEngine()