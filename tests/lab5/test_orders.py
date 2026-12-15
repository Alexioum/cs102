import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.lab5.orders import (
    ORDERS_PATH,
    Order,
    OrderError,
    format_products,
    format_short_address,
    is_valid_address,
    is_valid_phone,
    main,
    order_sort_key,
    parse_order,
    process_orders,
    validate_order,
)

EXPECTED_VALID = """87459;Молоко x2, Яблоки x2, Хлеб;Иванов Иван Иванович;Московская область. Москва. улица Пушкина;+7-912-345-67-89;MAX
31987;Сыр x2, Колбаса x2, Макароны;Петрова Анна;Ленинградская область. Санкт-Петербург. набережная реки Фонтанки;+7-921-456-78-90;MIDDLE
72901;Чай x2, Кофе x2;Михайлов Сергей Петрович;Англия. Лондон. Бейкер-стрит;+4-207-946-09-58;LOW
48276;Яблоки x2, Макароны;Алексеев Алексей Алексеевич;Лацио. Рим. Колизей;+3-061-234-56-78;MAX
31987;Сыр x2, Колбаса x2, Макароны;Петрова Анна Сергеевна;Иль-де-Франс. Париж. Шанз-Элизе;+3-214-020-50-50;MIDDLE
"""

EXPECTED_INVALID = """56342;2;+4-989-234-56
65829;2;+34-93-1234-567
84756;2;+8-131-234-5678
84756;1;Япония. Шибуя. Шибуя-кроссинг
90385;1;no data
"""


class ValidationTestCase(unittest.TestCase):
    def test_valid_address(self):
        self.assertTrue(is_valid_address("Российская Федерация. Москва. Москва. Новокузнецкая"))
        self.assertTrue(is_valid_address("Россия. Московская область. Москва. улица Пушкина"))

    def test_invalid_address(self):
        for bad in (
            "",
            "Япония. Шибуя. Шибуя-кроссинг",
            "Россия.Москва.Москва.Пушкина",
            "Россия. . Москва. Пушкина",
            "А. Б. В. Г. Д",
        ):
            self.assertFalse(is_valid_address(bad), bad)

    def test_valid_phone(self):
        self.assertTrue(is_valid_phone("+7-921-456-78-90"))
        self.assertTrue(is_valid_phone("+0-000-000-00-00"))

    def test_invalid_phone(self):
        for bad in (
            "",
            "+4-989-234-56",
            "+34-93-1234-567",
            "+8-131-234-5678",
            "7-921-456-78-90",
            "+7-92a-456-78-90",
        ):
            self.assertFalse(is_valid_phone(bad), bad)

    def test_validate_order_no_errors(self):
        order = Order(
            "87459",
            "Молоко, Хлеб",
            "Иванов Иван",
            "Россия. Московская область. Москва. улица Пушкина",
            "+7-912-345-67-89",
            "MAX",
        )
        self.assertEqual(validate_order(order), [])

    def test_validate_order_empty_fields_give_no_data(self):
        order = Order("11111", "Хлеб", "Петров Пётр", "", "", "LOW")
        self.assertEqual(
            validate_order(order),
            [
                OrderError("11111", 2, "no data"),
                OrderError("11111", 1, "no data"),
            ],
        )

    def test_validate_order_two_errors(self):
        order = Order(
            "84756",
            "Печенье, Сыр",
            "Васильева Анна Владимировна",
            "Япония. Шибуя. Шибуя-кроссинг",
            "+8-131-234-5678",
            "MAX",
        )
        self.assertEqual(
            validate_order(order),
            [
                OrderError("84756", 2, "+8-131-234-5678"),
                OrderError("84756", 1, "Япония. Шибуя. Шибуя-кроссинг"),
            ],
        )


class FormatAndSortTestCase(unittest.TestCase):
    def test_format_products_counts_and_order(self):
        self.assertEqual(
            format_products("Молоко, Яблоки, Хлеб, Яблоки, Молоко"),
            "Молоко x2, Яблоки x2, Хлеб",
        )
        self.assertEqual(
            format_products("Сыр, Колбаса, Макароны, Сыр, Колбаса"),
            "Сыр x2, Колбаса x2, Макароны",
        )
        self.assertEqual(format_products("Сметана"), "Сметана")

    def test_format_short_address_removes_country(self):
        self.assertEqual(
            format_short_address("Россия. Московская область. Москва. улица Пушкина"),
            "Московская область. Москва. улица Пушкина",
        )

    def test_sort_russia_first_then_alphabet_and_priority(self):
        orders = [
            Order("10001", "Хлеб", "А А", "Франция. Р. Г. У", "+3-111-111-11-11", "MAX"),
            Order("10002", "Хлеб", "А А", "Россия. Р. Г. У", "+7-111-111-11-11", "LOW"),
            Order("10003", "Хлеб", "А А", "Бельгия. Р. Г. У", "+3-111-111-11-11", "LOW"),
            Order("10004", "Хлеб", "А А", "Российская Федерация. Р. Г. У", "+7-111-111-11-11", "MAX"),
            Order("10005", "Хлеб", "А А", "Бельгия. Р. Г. У", "+3-111-111-11-11", "MAX"),
            Order("10006", "Хлеб", "А А", "Россия. Р. Г. У", "+7-111-111-11-11", "MIDDLE"),
        ]
        orders.sort(key=order_sort_key)
        self.assertEqual(
            [order.order_id for order in orders],
            ["10004", "10006", "10002", "10005", "10003", "10001"],
        )

    def test_parse_order_bad_columns_raises(self):
        with self.assertRaises(ValueError):
            parse_order("12345;Хлеб;Иванов Иван")


class ProcessOrdersTestCase(unittest.TestCase):
    def test_example_from_task_matches_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            valid_path = Path(tmp) / "order_country.txt"
            invalid_path = Path(tmp) / "non_valid_orders.txt"
            valid_count, error_count = process_orders(ORDERS_PATH, valid_path, invalid_path)
            self.assertEqual((valid_count, error_count), (5, 5))
            self.assertEqual(valid_path.read_text(encoding="utf-8"), EXPECTED_VALID)
            self.assertEqual(invalid_path.read_text(encoding="utf-8"), EXPECTED_INVALID)

    def test_customer_without_patronymic_is_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "orders.txt"
            valid_path = Path(tmp) / "order_country.txt"
            invalid_path = Path(tmp) / "non_valid_orders.txt"
            src.write_text(
                "12345;Сыр, Сыр;Петрова Анна;Россия. Москва. Москва. Тверская;+7-900-111-22-33;MAX\n",
                encoding="utf-8",
            )
            valid_count, error_count = process_orders(src, valid_path, invalid_path)
            self.assertEqual((valid_count, error_count), (1, 0))
            self.assertEqual(
                valid_path.read_text(encoding="utf-8"),
                "12345;Сыр x2;Петрова Анна;Москва. Москва. Тверская;+7-900-111-22-33;MAX\n",
            )
            self.assertEqual(invalid_path.read_text(encoding="utf-8"), "")

    def test_empty_file_produces_empty_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "orders.txt"
            valid_path = Path(tmp) / "order_country.txt"
            invalid_path = Path(tmp) / "non_valid_orders.txt"
            src.write_text("\n   \n", encoding="utf-8")
            self.assertEqual(process_orders(src, valid_path, invalid_path), (0, 0))
            self.assertEqual(valid_path.read_text(encoding="utf-8"), "")
            self.assertEqual(invalid_path.read_text(encoding="utf-8"), "")

    def test_main_runs_with_custom_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "orders.txt"
            src.write_text(ORDERS_PATH.read_text(encoding="utf-8"), encoding="utf-8")
            with patch("sys.argv", ["orders.py", str(src)]), patch("sys.stdout", new_callable=io.StringIO) as output:
                main()
            self.assertIn("Валидных заказов: 5", output.getvalue())
            self.assertIn("Ошибок валидации: 5", output.getvalue())
            self.assertEqual((Path(tmp) / "order_country.txt").read_text(encoding="utf-8"), EXPECTED_VALID)
            self.assertEqual((Path(tmp) / "non_valid_orders.txt").read_text(encoding="utf-8"), EXPECTED_INVALID)

    def test_main_missing_file_exits_with_error(self):
        with patch("sys.argv", ["orders.py", "/no/such/orders.txt"]), patch(
            "sys.stderr", new_callable=io.StringIO
        ) as errors:
            with self.assertRaises(SystemExit) as ctx:
                main()
        self.assertEqual(ctx.exception.code, 1)
        self.assertIn("Ошибка обработки", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
