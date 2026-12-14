import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

GUESS_PY = Path(__file__).parent / "guess.py"

HEADER = "1 から 100 までの数字を当ててください。"
PROMPT = "入力してください: "


def play(inputs):
    """guess.py に inputs を 1 行ずつ入力し、標準出力を行のリストで返す。

    キーボード入力と違って入力内容は画面に出ないため、
    プロンプトとその応答が同じ行に並ぶ（例: "入力してください: もっと大きい数字です"）。
    """
    result = subprocess.run(
        [sys.executable, str(GUESS_PY)],
        input="".join(f"{value}\n" for value in inputs),
        capture_output=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONUTF8": "1"},
        timeout=10,
    )
    if result.returncode != 0:
        raise AssertionError(f"guess.py が異常終了しました:\n{result.stderr}")
    return result.stdout.splitlines()


class GuessGameTest(unittest.TestCase):
    def reported_attempts(self, last_line):
        match = re.fullmatch(PROMPT + r"正解！ (\d+) 回で当てました", last_line)
        self.assertIsNotNone(match, f"正解メッセージではありません: {last_line!r}")
        return int(match.group(1))

    def test_guessing_upward_shows_bigger_hint_until_correct(self):
        lines = play(range(1, 101))

        self.assertEqual(lines[0], HEADER)
        attempts = self.reported_attempts(lines[-1])
        self.assertEqual(lines[1:-1], [PROMPT + "もっと大きい数字です"] * (attempts - 1))

    def test_guessing_downward_shows_smaller_hint_until_correct(self):
        lines = play(range(100, 0, -1))

        self.assertEqual(lines[0], HEADER)
        attempts = self.reported_attempts(lines[-1])
        self.assertEqual(lines[1:-1], [PROMPT + "もっと小さい数字です"] * (attempts - 1))

    def test_answer_changes_between_runs(self):
        # 1 から順に入力すると、当たるまでの回数がそのまま正解の数字になる。
        # 5 回とも偶然同じ数字になる確率は 1 億分の 1 なので、同じなら固定値とみなす。
        answers = {self.reported_attempts(play(range(1, 101))[-1]) for _ in range(5)}

        self.assertGreater(len(answers), 1)

    def test_non_number_input_is_asked_again_without_counting(self):
        lines = play(["abc", "", *range(1, 101)])

        retry = PROMPT + "整数を入力してください"
        self.assertEqual(lines[1:3], [retry, retry])
        attempts = self.reported_attempts(lines[-1])
        self.assertEqual(lines[3:-1], [PROMPT + "もっと大きい数字です"] * (attempts - 1))


if __name__ == "__main__":
    unittest.main()
