import io
import unittest
from unittest.mock import patch

from src.lab4.age_groups import AgeGroups, Respondent, main, parse_respondent

BOUNDS = [18, 25, 35, 45, 60, 80, 100]
EXAMPLE_INPUT = """Егоров Алан Петрович,7
Кошельков Захар Брониславович,105
Старостин Ростислав Ермолаевич,50
Иванов Варлам Якунович,88
Ярилова Розалия Трофимовна,29
Соколов Андрей Сергеевич,15
Дьячков Нисон Иринеевич,88
END
"""
EXAMPLE_OUTPUT = """101+: Кошельков Захар Брониславович (105)
81-100: Дьячков Нисон Иринеевич (88), Иванов Варлам Якунович (88)
46-60: Старостин Ростислав Ермолаевич (50)
26-35: Ярилова Розалия Трофимовна (29)
0-18: Соколов Андрей Сергеевич (15), Егоров Алан Петрович (7)
"""


class AgeGroupsTestCase(unittest.TestCase):
    def setUp(self):
        self.groups = AgeGroups(BOUNDS)

    def test_group_index_on_bounds(self):
        self.assertEqual(self.groups.group_index(0), 0)
        self.assertEqual(self.groups.group_index(18), 0)
        self.assertEqual(self.groups.group_index(19), 1)
        self.assertEqual(self.groups.group_index(100), 6)
        self.assertEqual(self.groups.group_index(101), 7)

    def test_group_names(self):
        self.assertEqual(self.groups.group_name(0), "0-18")
        self.assertEqual(self.groups.group_name(1), "19-25")
        self.assertEqual(self.groups.group_name(7), "101+")

    def test_sort_by_age_then_name(self):
        for name, age in [("Борисов Б", 30), ("Антонов А", 30), ("Власов В", 33)]:
            self.groups.add(Respondent(name, age))
        self.assertEqual(self.groups.report(), ["26-35: Власов В (33), Антонов А (30), Борисов Б (30)"])

    def test_empty_groups_are_skipped(self):
        self.assertEqual(self.groups.report(), [])
        self.groups.add(Respondent("Петров П", 40))
        self.assertEqual(self.groups.report(), ["36-45: Петров П (40)"])

    def test_bad_bounds(self):
        for bounds in ([], [25, 18], [18, 18, 25], [-1, 10]):
            with self.assertRaises(ValueError):
                AgeGroups(bounds)


class ParseTestCase(unittest.TestCase):
    def test_parse_respondent(self):
        self.assertEqual(parse_respondent("Иванов Иван Иванович, 25"), Respondent("Иванов Иван Иванович", 25))

    def test_parse_errors(self):
        for line in ("Иванов Иван", "Иванов,двадцать", ",20", "Иванов,124", "Иванов,-1"):
            with self.assertRaises(ValueError):
                parse_respondent(line)


class MainTestCase(unittest.TestCase):
    def run_main(self, args, text):
        with patch("sys.argv", ["age_groups.py"] + args), patch("sys.stdin", io.StringIO(text)), patch(
            "sys.stdout", new_callable=io.StringIO
        ) as output, patch("sys.stderr", new_callable=io.StringIO) as errors:
            main()
        return output.getvalue(), errors.getvalue()

    def test_example_from_task(self):
        output, errors = self.run_main([str(bound) for bound in BOUNDS], EXAMPLE_INPUT)
        self.assertEqual(output, EXAMPLE_OUTPUT)
        self.assertEqual(errors, "")

    def test_lines_after_end_and_bad_lines(self):
        output, errors = self.run_main(["18"], "Орлов О,18\nбез возраста\nEND\nПосле Конца,40\n")
        self.assertEqual(output, "0-18: Орлов О (18)\n")
        self.assertIn("Пропущена строка: без возраста", errors)

    def test_no_bounds(self):
        with self.assertRaises(SystemExit):
            self.run_main([], "END\n")


if __name__ == "__main__":
    unittest.main()
