import random

MIN_NUMBER = 1
MAX_NUMBER = 100


def main():
    answer = random.randint(MIN_NUMBER, MAX_NUMBER)
    attempts = 0

    print(f"{MIN_NUMBER} から {MAX_NUMBER} までの数字を当ててください。")

    while True:
        # 数字以外の入力は予想として扱わず、回数にも数えない
        try:
            guess = int(input("入力してください: "))
        except ValueError:
            print("整数を入力してください")
            continue
        attempts += 1

        if guess > answer:
            print("もっと小さい数字です")
        elif guess < answer:
            print("もっと大きい数字です")
        else:
            print(f"正解！ {attempts} 回で当てました")
            break


if __name__ == "__main__":
    main()
