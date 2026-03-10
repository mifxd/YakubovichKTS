import random

class YakubovichEngine:
    def __init__(self):
        self.sectors = ["СТЕЛС", "100", "200", "500", "0", "ДОЛЖОК"
                        "+", "400", "300", "БАНКРОТ", "НАЛОГ", "КОММУНИЗМ",
                        "ИНВЕСТ", "СДВИГ"]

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
        win_index = random.randint(0, len(self.sectors) - 1)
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