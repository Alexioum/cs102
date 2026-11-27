import io
import unittest
from unittest.mock import patch

from src.lab4.recommendations import (
    FILMS_PATH,
    HISTORY_PATH,
    Recommender,
    main,
    parse_ids,
    read_films,
    read_histories,
)

FILMS = {1: "Мстители: Финал", 2: "Хатико", 3: "Дюна", 4: "Унесенные призраками"}
HISTORIES = [[2, 1, 3], [1, 4, 3], [2, 2, 2, 2, 2, 3]]


class RecommenderTestCase(unittest.TestCase):
    def setUp(self):
        self.recommender = Recommender(FILMS, HISTORIES)

    def test_example_from_task(self):
        self.assertEqual(self.recommender.recommend([2, 4]), "Дюна")

    def test_half_of_films_is_enough(self):
        users = self.recommender.similar_users({2, 4})
        self.assertEqual(len(users), 3)
        self.assertEqual([weight for _, weight in users], [0.5, 0.5, 0.5])

    def test_less_than_half_is_not_similar(self):
        recommender = Recommender(FILMS, [[1, 4], [1, 2, 3]])
        users = recommender.similar_users({1, 2, 3})
        self.assertEqual(users, [([1, 2, 3], 1.0)])

    def test_count_views_counts_repeats(self):
        self.assertEqual(self.recommender.count_views(2), 6)
        self.assertEqual(self.recommender.count_views(3), 3)

    def test_watched_films_are_not_recommended(self):
        self.assertEqual(self.recommender.recommend([3]), "Хатико")
        self.assertEqual(self.recommender.recommend([2, 3]), "Мстители: Финал")

    def test_equal_views_give_smaller_id(self):
        recommender = Recommender(FILMS, [[1, 3], [1, 4]])
        self.assertEqual(recommender.recommend([1]), "Дюна")

    def test_no_recommendation(self):
        self.assertIsNone(self.recommender.recommend([]))
        self.assertIsNone(self.recommender.recommend([1, 2, 3, 4]))
        self.assertIsNone(Recommender(FILMS, [[1], [3]]).recommend([2, 4]))

    def test_weighted_prefers_closer_users(self):
        histories = [[1, 2, 3], [1, 2, 3], [1, 4], [2, 4], [4, 4, 4]]
        recommender = Recommender(FILMS, histories)
        self.assertEqual(recommender.recommend([1, 2]), "Унесенные призраками")
        self.assertEqual(recommender.recommend_weighted([1, 2]), "Дюна")


class InputTestCase(unittest.TestCase):
    def test_parse_ids(self):
        self.assertEqual(parse_ids("2,4"), [2, 4])
        self.assertEqual(parse_ids(" 2, 4 \n"), [2, 4])
        self.assertEqual(parse_ids(""), [])

    def test_parse_ids_error(self):
        with self.assertRaises(ValueError):
            parse_ids("2,abc")

    def test_files(self):
        films = read_films(FILMS_PATH)
        histories = read_histories(HISTORY_PATH)
        self.assertEqual(films[3], "Дюна")
        self.assertEqual(histories[:3], HISTORIES)

    def test_main(self):
        with patch("builtins.input", return_value="2,4"), patch("sys.stdout", new_callable=io.StringIO) as output:
            main()
        self.assertEqual(output.getvalue(), "Дюна\n")

    def test_main_bad_input(self):
        with patch("builtins.input", return_value="два"), patch("sys.stdout", new_callable=io.StringIO) as output:
            main()
        self.assertIn("через запятую", output.getvalue())


if __name__ == "__main__":
    unittest.main()
