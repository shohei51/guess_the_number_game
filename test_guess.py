import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GUESS_PY = Path(__file__).parent / "guess.py"

MENU = [
    "難易度を選んでください。",
    "1: 易しい (1〜10)",
    "2: 普通 (1〜100)",
    "3: 難しい (1〜1000)",
]
CHOICE_PROMPT = "番号を入力してください: "
PROMPT = "入力してください: "
# 難易度メニュー 4 行 + 範囲の案内 + 回数の案内。ここから後ろが予想のやり取り。
INTRO_LINES = 6

# 正解を固定して guess.py を動かすための起動スクリプト。
# random.randint を差し替え、どの範囲で呼ばれたかを標準エラーに記録する。
FIXED_ANSWER_RUNNER = """
import random, runpy, sys

answer = int(sys.argv[2])

def fixed_randint(low, high):
    print(f"randint({low}, {high})", file=sys.stderr)
    return answer

random.randint = fixed_randint
runpy.run_path(sys.argv[1], run_name="__main__")
"""


class GuessGameTest(unittest.TestCase):
    def setUp(self):
        # history.txt は実行した場所に作られるので、テストごとに空のフォルダで動かす
        workdir = tempfile.TemporaryDirectory()
        self.addCleanup(workdir.cleanup)
        self.workdir = Path(workdir.name)

    def run_game(self, inputs, answer=None):
        """guess.py に inputs を 1 行ずつ入力して最後まで動かす。answer を渡すと正解を固定する。"""
        command = [sys.executable, str(GUESS_PY)]
        if answer is not None:
            command = [sys.executable, "-c", FIXED_ANSWER_RUNNER, str(GUESS_PY), str(answer)]
        result = subprocess.run(
            command,
            input="".join(f"{value}\n" for value in inputs),
            capture_output=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONUTF8": "1"},
            cwd=self.workdir,
            timeout=10,
        )
        if result.returncode != 0:
            raise AssertionError(f"guess.py が異常終了しました:\n{result.stderr}")
        return result

    def play(self, inputs, answer=None):
        """ゲームを最後まで動かし、標準出力を行のリストで返す。

        キーボード入力と違って入力内容は画面に出ないため、
        プロンプトとその応答が同じ行に並ぶ（例: "入力してください: もっと大きい数字です"）。
        """
        return self.run_game(inputs, answer).stdout.splitlines()

    def test_plays_from_difficulty_choice_to_correct_answer(self):
        lines = self.play(["2", 50, 25, 40, 42], answer=42)

        self.assertEqual(lines, MENU + [
            CHOICE_PROMPT + "1 から 100 までの数字を当ててください。",
            "チャンスは 10 回です。",
            PROMPT + "もう少し小さい数字です（残り 9 回）",
            PROMPT + "もっと大きい数字です（残り 8 回）",
            PROMPT + "もう少し大きい数字です（残り 7 回）",
            PROMPT + "正解！ 4 回で当てました",
        ])

    def test_difficulty_decides_range_and_chances(self):
        cases = [("1", 10, 5), ("2", 100, 10), ("3", 1000, 15)]
        for choice, max_number, chances in cases:
            with self.subTest(choice=choice):
                # 0 は必ず外れなので、チャンスの回数ちょうどでゲームオーバーになるはず
                result = self.run_game([choice] + [0] * chances, answer=1)
                lines = result.stdout.splitlines()

                self.assertEqual(result.stderr, f"randint(1, {max_number})\n")
                self.assertEqual(lines[4:INTRO_LINES], [
                    CHOICE_PROMPT + f"1 から {max_number} までの数字を当ててください。",
                    f"チャンスは {chances} 回です。",
                ])
                self.assertEqual(len(lines) - INTRO_LINES, chances)
                self.assertEqual(lines[-1], PROMPT + "ゲームオーバー！ 正解は 1 でした")

    def test_unknown_difficulty_is_asked_again(self):
        lines = self.play(["9", "abc", "", "2", 42], answer=42)

        retry = CHOICE_PROMPT + "1、2、3 のどれかを入力してください"
        self.assertEqual(lines[4:8], [
            retry,
            retry,
            retry,
            CHOICE_PROMPT + "1 から 100 までの数字を当ててください。",
        ])

    def test_difficulty_choice_ignores_surrounding_spaces(self):
        lines = self.play([" 2 ", 42], answer=42)

        self.assertEqual(lines[4], CHOICE_PROMPT + "1 から 100 までの数字を当ててください。")

    def test_hint_depends_on_distance_from_answer(self):
        lines = self.play(["2", 80, 79, 61, 60, 20, 21, 39, 40, 50], answer=50)

        self.assertEqual(lines[INTRO_LINES:], [
            PROMPT + "もっとずっと小さい数字です（残り 9 回）",  # 差 30
            PROMPT + "もっと小さい数字です（残り 8 回）",  # 差 29
            PROMPT + "もっと小さい数字です（残り 7 回）",  # 差 11
            PROMPT + "もう少し小さい数字です（残り 6 回）",  # 差 10
            PROMPT + "もっとずっと大きい数字です（残り 5 回）",  # 差 30
            PROMPT + "もっと大きい数字です（残り 4 回）",  # 差 29
            PROMPT + "もっと大きい数字です（残り 3 回）",  # 差 11
            PROMPT + "もう少し大きい数字です（残り 2 回）",  # 差 10
            PROMPT + "正解！ 9 回で当てました",
        ])

    def test_hint_distance_scales_with_difficulty(self):
        lines = self.play(["1", 8, 7, 6, 5], answer=5)

        self.assertEqual(lines[INTRO_LINES:], [
            PROMPT + "もっとずっと小さい数字です（残り 4 回）",  # 差 3
            PROMPT + "もっと小さい数字です（残り 3 回）",  # 差 2
            PROMPT + "もう少し小さい数字です（残り 2 回）",  # 差 1
            PROMPT + "正解！ 4 回で当てました",
        ])

    def test_game_over_reveals_answer_after_last_chance(self):
        lines = self.play(["1", 0, 0, 0, 0, 0], answer=5)

        self.assertEqual(lines[INTRO_LINES:], [
            PROMPT + "もっとずっと大きい数字です（残り 4 回）",
            PROMPT + "もっとずっと大きい数字です（残り 3 回）",
            PROMPT + "もっとずっと大きい数字です（残り 2 回）",
            PROMPT + "もっとずっと大きい数字です（残り 1 回）",
            PROMPT + "ゲームオーバー！ 正解は 5 でした",
        ])

    def test_correct_guess_on_last_chance_wins(self):
        lines = self.play(["1", 0, 0, 0, 0, 5], answer=5)

        self.assertEqual(lines[-1], PROMPT + "正解！ 5 回で当てました")

    def test_non_number_input_is_asked_again_without_using_a_chance(self):
        # チャンス 5 回の難易度で、数字以外を 2 回はさんでも 5 回目の予想まで進める
        lines = self.play(["1", "abc", "", 0, 0, 0, 0, 5], answer=5)

        retry = PROMPT + "整数を入力してください"
        self.assertEqual(lines[INTRO_LINES:INTRO_LINES + 2], [retry, retry])
        self.assertEqual(lines[-1], PROMPT + "正解！ 5 回で当てました")

    def test_answer_changes_between_runs(self):
        # 正解を固定せずに遊ぶ。難しい (1〜1000) で 0 を 15 回入れると必ずゲームオーバーになり、
        # 正解が表示される。3 回とも偶然同じ数字になる確率は 100 万分の 1。
        last_lines = {self.play(["3"] + [0] * 15)[-1] for _ in range(3)}

        for line in last_lines:
            self.assertRegex(line, r"ゲームオーバー！ 正解は \d+ でした$")
        self.assertGreater(len(last_lines), 1)

    def test_each_game_appends_its_result_to_history(self):
        self.play(["2", 50, 42], answer=42)
        self.play(["1", 0, 0, 0, 0, 0], answer=3)

        history = (self.workdir / "history.txt").read_text(encoding="utf-8").splitlines()
        timestamp = r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}"
        self.assertEqual(len(history), 2)
        self.assertRegex(history[0], f"^{timestamp}, 難易度: 普通, 結果: 正解, 回数: 2, 答え: 42$")
        self.assertRegex(history[1], f"^{timestamp}, 難易度: 易しい, 結果: ゲームオーバー, 回数: 5, 答え: 3$")


if __name__ == "__main__":
    unittest.main()
