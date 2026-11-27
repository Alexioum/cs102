"""Разбивка респондентов опроса по возрастным группам."""

import sys
from dataclasses import dataclass

MAX_AGE = 123


@dataclass
class Respondent:
    """Участник опроса."""

    name: str
    age: int


def parse_respondent(line: str) -> Respondent:
    """Разобрать строку вида "Иванов Иван Иванович,25"."""
    name, age_text = line.rsplit(",", 1)
    age = int(age_text)
    if not name.strip() or not 0 <= age <= MAX_AGE:
        raise ValueError(f"Неверная строка: {line}")
    return Respondent(name.strip(), age)


class AgeGroups:
    """Границы возрастных групп и респонденты, разложенные по группам."""

    def __init__(self, bounds: list[int]) -> None:
        if not bounds or bounds[0] < 0 or bounds != sorted(set(bounds)):
            raise ValueError("Границы должны быть возрастающими неотрицательными числами")
        self.bounds = bounds
        self.groups: list[list[Respondent]] = [[] for _ in range(len(bounds) + 1)]

    def group_index(self, age: int) -> int:
        """Номер группы для возраста: 0 - самая младшая группа."""
        for index, bound in enumerate(self.bounds):
            if age <= bound:
                return index
        return len(self.bounds)

    def group_name(self, index: int) -> str:
        """Подпись группы, например "19-25" или "101+"."""
        if index == len(self.bounds):
            return f"{self.bounds[-1] + 1}+"
        start = 0 if index == 0 else self.bounds[index - 1] + 1
        return f"{start}-{self.bounds[index]}"

    def add(self, respondent: Respondent) -> None:
        """Положить респондента в его группу."""
        self.groups[self.group_index(respondent.age)].append(respondent)

    def report(self) -> list[str]:
        """Строки результата: от старшей группы к младшей, пустые группы пропускаются."""
        lines = []
        for index in range(len(self.groups) - 1, -1, -1):
            people = sorted(self.groups[index], key=lambda person: (-person.age, person.name))
            if people:
                names = ", ".join(f"{person.name} ({person.age})" for person in people)
                lines.append(f"{self.group_name(index)}: {names}")
        return lines


def main() -> None:
    """Прочитать границы из аргументов, респондентов из ввода и напечатать группы."""
    try:
        groups = AgeGroups([int(arg) for arg in sys.argv[1:]])
    except ValueError:
        print("Пример запуска: python age_groups.py 18 25 35 45 60 80 100", file=sys.stderr)
        sys.exit(1)

    for line in sys.stdin:
        text = line.strip()
        if text == "END":
            break
        if not text:
            continue
        try:
            groups.add(parse_respondent(text))
        except ValueError:
            print(f"Пропущена строка: {text}", file=sys.stderr)

    for result in groups.report():
        print(result)


if __name__ == "__main__":
    main()
