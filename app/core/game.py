import random


class YakubovichEngine:
    def __init__(self):
        self.sectors = [
            "500", "БАНКРОТ", "100", "СТЕЛС", "300", "ИНВЕСТ",
            "200", "+", "400", "НАЛОГ", "150", "СДВИГ", "350", "КОММУНИЗМ",
            "250", "ДОЛЖОК", "450", "0", "550", "600"
        ]

        self.weights = {
            "500": 10, "100": 12, "300": 10, "200": 12, "400": 10,
            "150": 12, "350": 10, "250": 10, "450": 8, "0": 7,
            "550": 6, "600": 5,
            # Спец-сектора
            "БАНКРОТ": 4, "СТЕЛС": 6, "ИНВЕСТ": 5, "+": 8,
            "НАЛОГ": 5, "СДВИГ": 6, "КОММУНИЗМ": 4, "ДОЛЖОК": 3
        }

    def spin(self) -> dict:
        special_indices = [i for i, s in enumerate(self.sectors) if not s.isdigit()]
        score_indices = [i for i, s in enumerate(self.sectors) if s.isdigit()]

        if random.randint(1, 3) == 3:
            target_indices = special_indices
        else:
            target_indices = score_indices

        target_weights = [self.weights[self.sectors[i]] for i in target_indices]
        win_index = random.choices(target_indices, weights=target_weights, k=1)[0]

        return {
            "win_index": win_index,
            "value": self.sectors[win_index]
        }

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