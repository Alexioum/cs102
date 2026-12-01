"""Рекомендация фильма по истории просмотров пользователей."""

import sys
from pathlib import Path

FILMS_PATH = Path(__file__).with_name("films.txt")
HISTORY_PATH = Path(__file__).with_name("history.txt")


def parse_ids(text: str) -> list[int]:
    """Превратить строку "2,4" в список [2, 4]."""
    return [int(part) for part in text.split(",") if part.strip()]


def read_films(path: Path) -> dict[int, str]:
    """Прочитать файл со строками вида "3,Дюна"."""
    films = {}
    with open(path, encoding="utf-8") as file:
        for line in file:
            if line.strip():
                film_id, title = line.strip().split(",", 1)
                films[int(film_id)] = title
    return films


def read_histories(path: Path) -> list[list[int]]:
    """Прочитать историю просмотров: одна строка - один пользователь."""
    with open(path, encoding="utf-8") as file:
        return [parse_ids(line) for line in file if line.strip()]


class Recommender:
    """Подбирает фильм по истории просмотров других пользователей."""

    def __init__(self, films: dict[int, str], histories: list[list[int]]) -> None:
        self.films = films
        self.histories = histories

    def similar_users(self, watched: set[int]) -> list[tuple[list[int], float]]:
        """Найти пользователей, которые посмотрели хотя бы половину фильмов из watched.

        Для каждого возвращается его история и доля совпадения от 0.5 до 1.
        """
        if not watched:
            return []
        result = []
        for history in self.histories:
            common = len(watched & set(history))
            if common * 2 >= len(watched):
                result.append((history, common / len(watched)))
        return result

    def count_views(self, film_id: int) -> int:
        """Сколько раз фильм смотрели все пользователи сервиса."""
        return sum(history.count(film_id) for history in self.histories)

    def recommend(self, watched: list[int]) -> str | None:
        """Основной алгоритм: самый просматриваемый фильм у похожих пользователей."""
        watched_set = set(watched)
        scores: dict[int, float] = {}
        for history, _ in self.similar_users(watched_set):
            for film_id in history:
                if film_id not in watched_set:
                    scores[film_id] = self.count_views(film_id)
        return self.best_film(scores)

    def recommend_weighted(self, watched: list[int]) -> str | None:
        """Усложнение: просмотр похожего пользователя считается с весом его совпадения."""
        watched_set = set(watched)
        scores: dict[int, float] = {}
        for history, weight in self.similar_users(watched_set):
            for film_id in history:
                if film_id not in watched_set:
                    scores[film_id] = scores.get(film_id, 0) + weight
        return self.best_film(scores)

    def best_film(self, scores: dict[int, float]) -> str | None:
        """Название фильма с наибольшим счётом. При равенстве берётся меньший номер."""
        if not scores:
            return None
        best_id = max(sorted(scores), key=lambda film_id: scores[film_id])
        return self.films[best_id]


def main() -> None:
    """Прочитать просмотры пользователя и напечатать рекомендацию."""
    recommender = Recommender(read_films(FILMS_PATH), read_histories(HISTORY_PATH))
    try:
        watched = parse_ids(input())
    except ValueError:
        print("Нужно ввести номера фильмов через запятую, например: 2,4")
        return

    if "--weighted" in sys.argv:
        film = recommender.recommend_weighted(watched)
    else:
        film = recommender.recommend(watched)

    if film is None:
        print("Не удалось подобрать фильм")
    else:
        print(film)


if __name__ == "__main__":
    main()
