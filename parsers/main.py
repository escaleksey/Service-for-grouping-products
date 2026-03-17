import csv
import re

input_file = "amazon-meta.txt"
output_file = "products.csv"

products = []
current = {}
categories = []
read_categories = False


def extract_category_names(category_line: str) -> list[str]:
    """
    Из строки вида
    |Books[283155]|Subjects[1000]|Religion & Spirituality[22]|Christianity[12290]|Clergy[12360]|Preaching[12368]
    возвращает список:
    ['Books', 'Subjects', 'Religion & Spirituality', 'Christianity', 'Clergy', 'Preaching']
    """
    parts = category_line.split("|")
    result = []

    for part in parts:
        part = part.strip()
        if not part:
            continue

        # убираем [12345] в конце
        name = re.sub(r"\[\d+\]$", "", part).strip()
        if name:
            result.append(name)

    return result


def extract_category_levels(category_lines: list[str]) -> tuple[str, str, str]:
    """
    Берёт первую категорию товара и выделяет:
    - main_category
    - sub_category
    - leaf_category
    """
    if not category_lines:
        return "", "", ""

    names = extract_category_names(category_lines[0])

    if not names:
        return "", "", ""

    main_category = names[0] if len(names) > 0 else ""
    leaf_category = names[-1] if len(names) > 0 else ""

    # Часто второй элемент = Subjects, поэтому логичнее брать первый "содержательный" после него
    if len(names) >= 3 and names[1].lower() == "subjects":
        sub_category = names[2]
    elif len(names) >= 2:
        sub_category = names[1]
    else:
        sub_category = ""

    return main_category, sub_category, leaf_category


with open(input_file, "r", encoding="utf-8", errors="ignore") as f:
    for line in f:
        line = line.rstrip()

        if line.startswith("Id:"):
            if current:
                current["categories"] = " || ".join(categories)

                main_category, sub_category, leaf_category = extract_category_levels(categories)
                current["main_category"] = main_category
                current["sub_category"] = sub_category
                current["leaf_category"] = leaf_category

                products.append(current)

            current = {}
            categories = []
            read_categories = False
            current["id"] = line.split()[1]

        elif line.startswith("ASIN:"):
            current["asin"] = line.split()[1]

        elif line.strip().startswith("title:"):
            current["title"] = line.replace("title:", "").strip()

        elif line.strip().startswith("group:"):
            current["group"] = line.split(":", 1)[1].strip()

        elif line.strip().startswith("salesrank:"):
            current["salesrank"] = line.split(":", 1)[1].strip()

        elif line.strip().startswith("similar:"):
            parts = line.split()
            current["similar"] = ",".join(parts[2:])

        elif line.strip().startswith("categories:"):
            read_categories = True

        elif read_categories and line.strip().startswith("|"):
            categories.append(line.strip())

        elif line.strip().startswith("reviews:"):
            read_categories = False

    # последний товар
    if current:
        current["categories"] = " || ".join(categories)

        main_category, sub_category, leaf_category = extract_category_levels(categories)
        current["main_category"] = main_category
        current["sub_category"] = sub_category
        current["leaf_category"] = leaf_category

        products.append(current)


with open(output_file, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "id",
            "asin",
            "title",
            "group",
            "salesrank",
            "similar",
            "categories",
            "main_category",
            "sub_category",
            "leaf_category",
        ]
    )
    writer.writeheader()
    writer.writerows(products)

print(f"Готово! Создан файл {output_file}")