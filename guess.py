import random
from datetime import datetime

MIN_NUMBER = 1
HISTORY_FILE = "history.txt"

DIFFICULTIES = {
    "1": {"name": "易しい", "max_number": 10, "max_attempts": 5},
    "2": {"name": "普通", "max_number": 100, "max_attempts": 10},
    "3": {"name": "難しい", "max_number": 1000, "max_attempts": 15},
}


def choose_difficulty():
    print("難易度を選んでください。")
    for key, difficulty in DIFFICULTIES.items():
        print(f"{key}: {difficulty['name']} ({MIN_NUMBER}〜{difficulty['max_number']})")

    while True:
        choice = input("番号を入力してください: ").strip()
        if choice in DIFFICULTIES:
            return DIFFICULTIES[choice]
        print(f"{'、'.join(DIFFICULTIES)} のどれかを入力してください")


def ask_number():
    # 数字以外の入力は予想として扱わない。ここで聞き直すので回数も減らない
    while True:
        try:
            return int(input("入力してください: "))
        except ValueError:
            print("整数を入力してください")


def make_hint(guess, answer, max_number):
    # 難易度で範囲の広さが変わるので、「近い・遠い」の基準も範囲に比例させる
    difference = abs(guess - answer)
    if difference <= max_number // 10:
        degree = "もう少し"
    elif difference >= max_number * 3 // 10:
        degree = "もっとずっと"
    else:
        degree = "もっと"

    direction = "小さい" if guess > answer else "大きい"
    return f"{degree}{direction}数字です"


def save_history(difficulty_name, result, attempts, answer):
    played_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(HISTORY_FILE, "a", encoding="utf-8") as file:
        file.write(
            f"{played_at}, 難易度: {difficulty_name}, 結果: {result}, "
            f"回数: {attempts}, 答え: {answer}\n"
        )


def main():
    difficulty = choose_difficulty()
    max_number = difficulty["max_number"]
    max_attempts = difficulty["max_attempts"]
    answer = random.randint(MIN_NUMBER, max_number)

    print(f"{MIN_NUMBER} から {max_number} までの数字を当ててください。")
    print(f"チャンスは {max_attempts} 回です。")

    attempts = 0
    is_correct = False
    while attempts < max_attempts and not is_correct:
        guess = ask_number()
        attempts += 1

        if guess == answer:
            is_correct = True
        elif attempts < max_attempts:
            hint = make_hint(guess, answer, max_number)
            print(f"{hint}（残り {max_attempts - attempts} 回）")

    if is_correct:
        print(f"正解！ {attempts} 回で当てました")
        result = "正解"
    else:
        print(f"ゲームオーバー！ 正解は {answer} でした")
        result = "ゲームオーバー"

    save_history(difficulty["name"], result, attempts, answer)


if __name__ == "__main__":
    main()
