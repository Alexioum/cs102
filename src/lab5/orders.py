"""Проверка и сортировка заказов продуктового онлайн-магазина."""

import re
import sys
from dataclasses import dataclass
from pathlib import Path

ORDERS_PATH = Path(__file__).with_name("orders.txt")
VALID_PATH = Path(__file__).with_name("order_country.txt")
INVALID_PATH = Path(__file__).with_name("non_valid_orders.txt")

PHONE_PATTERN = re.compile(r"\+[0-9]-[0-9]{3}-[0-9]{3}-[0-9]{2}-[0-9]{2}")
RUSSIA_NAMES = {"Россия", "Российская Федерация"}
PRIORITY_ORDER = {"MAX": 0, "MIDDLE": 1, "LOW": 2}
NO_DATA = "no data"


@dataclass
class Order:
    """Один заказ из входного файла."""

    order_id: str
    products: str
    customer: str
    address: str
    phone: str
    priority: str


@dataclass
class OrderError:
    """Одна ошибка валидации заказа."""

    order_id: str
    error_type: int
    value: str


def parse_order(line: str) -> Order:
    """Разобрать строку файла заказов на 6 полей, разделённых точкой с запятой."""
    parts = [part.strip() for part in line.strip().split(";")]
    if len(parts) != 6:
        raise ValueError(f"Ожидается 6 колонок: {line.strip()}")
    return Order(
        order_id=parts[0],
        products=parts[1],
        customer=parts[2],
        address=parts[3],
        phone=parts[4],
        priority=parts[5],
    )


def is_valid_address(address: str) -> bool:
    """Проверить шаблон адреса: Страна. Регион. Город. Улица."""
    parts = address.split(". ")
    return len(parts) == 4 and all(part.strip() for part in parts)


def is_valid_phone(phone: str) -> bool:
    """Проверить шаблон телефона: +x-xxx-xxx-xx-xx, где x - цифра 0-9."""
    return bool(PHONE_PATTERN.fullmatch(phone))


def validate_order(order: Order) -> list[OrderError]:
    """Проверить заказ на ошибки телефона (тип 2) и адреса (тип 1)."""
    errors: list[OrderError] = []
    if not is_valid_phone(order.phone):
        errors.append(OrderError(order.order_id, 2, order.phone or NO_DATA))
    if not is_valid_address(order.address):
        errors.append(OrderError(order.order_id, 1, order.address or NO_DATA))
    return errors


def format_products(products_text: str) -> str:
    """Свернуть повторяющиеся продукты: 'Сыр, Колбаса, Сыр' -> 'Сыр x2, Колбаса'."""
    counts: dict[str, int] = {}
    for item in products_text.split(", "):
        name = item.strip()
        if name:
            counts[name] = counts.get(name, 0) + 1
    parts = [f"{name} x{count}" if count > 1 else name for name, count in counts.items()]
    return ", ".join(parts)


def extract_country(address: str) -> str:
    """Выделить страну из валидного адреса."""
    return address.split(". ", 1)[0]


def format_short_address(address: str) -> str:
    """Убрать страну из валидного адреса и оставить 'Регион. Город. Улица'."""
    return address.split(". ", 1)[1]


def order_sort_key(order: Order) -> tuple[int, str, int]:
    """Ключ сортировки: сначала Россия, затем страны по алфавиту, внутри по приоритету MAX -> LOW."""
    country = extract_country(order.address)
    is_russia = country in RUSSIA_NAMES
    country_group = 0 if is_russia else 1
    country_name = "" if is_russia else country
    priority_rank = PRIORITY_ORDER.get(order.priority, len(PRIORITY_ORDER))
    return (country_group, country_name, priority_rank)


def format_valid_order(order: Order) -> str:
    """Сформировать строку валидного заказа для файла order_country.txt."""
    products = format_products(order.products)
    short_address = format_short_address(order.address)
    return f"{order.order_id};{products};{order.customer};{short_address};{order.phone};{order.priority}"


def format_error(error: OrderError) -> str:
    """Сформировать строку ошибки для файла non_valid_orders.txt."""
    return f"{error.order_id};{error.error_type};{error.value}"


def process_orders(input_path: Path, valid_path: Path, invalid_path: Path) -> tuple[int, int]:
    """Прочитать заказы из файла, провалидировать, отсортировать и сохранить результаты."""
    valid_orders: list[Order] = []
    all_errors: list[OrderError] = []

    with open(input_path, encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue
            order = parse_order(line)
            errors = validate_order(order)
            if errors:
                all_errors.extend(errors)
            else:
                valid_orders.append(order)

    valid_orders.sort(key=order_sort_key)

    valid_lines = [format_valid_order(order) for order in valid_orders]
    invalid_lines = [format_error(error) for error in all_errors]

    valid_path.write_text("\n".join(valid_lines) + ("\n" if valid_lines else ""), encoding="utf-8")
    invalid_path.write_text("\n".join(invalid_lines) + ("\n" if invalid_lines else ""), encoding="utf-8")

    return len(valid_orders), len(all_errors)


def main() -> None:
    """Запустить обработку заказов. Первым аргументом можно передать путь к входному файлу."""
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ORDERS_PATH
    valid_path = input_path.with_name(VALID_PATH.name)
    invalid_path = input_path.with_name(INVALID_PATH.name)
    try:
        valid_count, error_count = process_orders(input_path, valid_path, invalid_path)
    except (OSError, ValueError) as exc:
        print(f"Ошибка обработки: {exc}", file=sys.stderr)
        sys.exit(1)
    print(f"Валидных заказов: {valid_count} -> {valid_path.name}")
    print(f"Ошибок валидации: {error_count} -> {invalid_path.name}")


if __name__ == "__main__":
    main()
