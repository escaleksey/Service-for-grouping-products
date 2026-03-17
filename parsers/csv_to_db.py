import os
import re
import logging
from typing import Optional

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv


load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

BATCH_SIZE = 1000


def get_connection():
    logging.info("Подключение к базе данных...")
    conn = psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
    )
    conn.autocommit = False
    logging.info("Подключение к БД успешно установлено")
    return conn


def clean_int(value) -> Optional[int]:
    if pd.isna(value) or value == "":
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def clean_text(value) -> Optional[str]:
    if pd.isna(value):
        return None
    value = str(value).strip()
    return value if value else None


def split_categories(raw_categories) -> list[str]:
    if pd.isna(raw_categories) or not str(raw_categories).strip():
        return []
    parts = [part.strip() for part in str(raw_categories).split(" || ")]
    return [part for part in parts if part]


def extract_category_levels(category_path: str) -> tuple[Optional[str], Optional[str], Optional[str]]:
    if not category_path:
        return None, None, None

    raw_parts = category_path.split("|")
    names = []

    for part in raw_parts:
        part = part.strip()
        if not part:
            continue
        name = re.sub(r"\[\d+\]$", "", part).strip()
        if name:
            names.append(name)

    if not names:
        return None, None, None

    main_category = names[0]
    leaf_category = names[-1]

    if len(names) >= 3 and names[1].lower() == "subjects":
        sub_category = names[2]
    elif len(names) >= 2:
        sub_category = names[1]
    else:
        sub_category = None

    return main_category, sub_category, leaf_category


def split_similar(similar_value) -> list[str]:
    if pd.isna(similar_value) or not str(similar_value).strip():
        return []
    return [item.strip() for item in str(similar_value).split(",") if item.strip()]


def preload_categories(cur) -> dict[str, int]:
    logging.info("Предзагрузка категорий из БД...")
    cur.execute("SELECT id, category_path FROM categories")
    rows = cur.fetchall()
    cache = {category_path: category_id for category_id, category_path in rows}
    logging.info("Предзагружено категорий: %s", len(cache))
    return cache


def flush_batch(
    conn,
    cur,
    products_batch: list[tuple],
    categories_to_upsert: dict[str, tuple],
    product_categories_batch: list[tuple],
    product_links_batch: list[tuple],
    category_cache: dict[str, int],
    batch_no: int,
):
    if not products_batch and not categories_to_upsert and not product_categories_batch and not product_links_batch:
        return

    logging.info(
        "Batch %s: products=%s, new_categories=%s, product_categories=%s, product_links=%s",
        batch_no,
        len(products_batch),
        len(categories_to_upsert),
        len(product_categories_batch),
        len(product_links_batch),
    )

    # 1. products
    if products_batch:
        execute_values(
            cur,
            """
            INSERT INTO products (id, asin, title, product_group, salesrank)
            VALUES %s
            ON CONFLICT (id) DO UPDATE SET
                asin = EXCLUDED.asin,
                title = EXCLUDED.title,
                product_group = EXCLUDED.product_group,
                salesrank = EXCLUDED.salesrank
            """,
            products_batch,
            page_size=1000,
        )

    # 2. categories
    if categories_to_upsert:
        category_values = list(categories_to_upsert.values())

        execute_values(
            cur,
            """
            INSERT INTO categories (category_path, main_category, sub_category, leaf_category)
            VALUES %s
            ON CONFLICT (category_path) DO UPDATE SET
                main_category = EXCLUDED.main_category,
                sub_category = EXCLUDED.sub_category,
                leaf_category = EXCLUDED.leaf_category
            """,
            category_values,
            page_size=1000,
        )

        paths = list(categories_to_upsert.keys())
        cur.execute(
            "SELECT id, category_path FROM categories WHERE category_path = ANY(%s)",
            (paths,)
        )
        for category_id, category_path in cur.fetchall():
            category_cache[category_path] = category_id

    # 3. product_categories
    if product_categories_batch:
        execute_values(
            cur,
            """
            INSERT INTO product_categories (product_id, category_id)
            VALUES %s
            ON CONFLICT DO NOTHING
            """,
            product_categories_batch,
            page_size=1000,
        )

    # 4. product_links
    if product_links_batch:
        execute_values(
            cur,
            """
            INSERT INTO product_links (product_id, similar_product_asin)
            VALUES %s
            ON CONFLICT DO NOTHING
            """,
            product_links_batch,
            page_size=1000,
        )

    conn.commit()
    logging.info("Batch %s committed", batch_no)


def load_products(csv_path: str):
    logging.info("Чтение CSV файла: %s", csv_path)
    df = pd.read_csv(csv_path)
    total_rows = len(df)
    logging.info("CSV загружен, строк: %s", total_rows)

    conn = get_connection()

    inserted_products = 0
    inserted_product_categories = 0
    inserted_product_links = 0
    skipped_rows = 0

    products_batch: list[tuple] = []
    categories_to_upsert: dict[str, tuple] = {}
    product_categories_batch: list[tuple] = []
    product_links_batch: list[tuple] = []

    try:
        with conn.cursor() as cur:
            category_cache = preload_categories(cur)
            batch_no = 0

            for index, row in df.iterrows():
                product_id = clean_int(row.get("id"))
                asin = clean_text(row.get("asin"))
                title = clean_text(row.get("title"))
                product_group = clean_text(row.get("group"))
                salesrank = clean_int(row.get("salesrank"))
                raw_categories = row.get("categories")
                raw_similar = row.get("similar")

                if product_id is None or asin is None:
                    skipped_rows += 1
                    if (index + 1) % 1000 == 0:
                        logging.info("Пропущено строк: %s", skipped_rows)
                    continue

                products_batch.append((product_id, asin, title, product_group, salesrank))
                inserted_products += 1

                # категории
                category_paths = split_categories(raw_categories)
                for category_path in category_paths:
                    if category_path not in category_cache and category_path not in categories_to_upsert:
                        main_category, sub_category, leaf_category = extract_category_levels(category_path)
                        categories_to_upsert[category_path] = (
                            category_path,
                            main_category,
                            sub_category,
                            leaf_category,
                        )

                # связи товар-категория
                for category_path in category_paths:
                    category_id = category_cache.get(category_path)
                    if category_id is not None:
                        product_categories_batch.append((product_id, category_id))
                        inserted_product_categories += 1

                # связи similar
                similar_asins = split_similar(raw_similar)
                for similar_asin in similar_asins:
                    product_links_batch.append((product_id, similar_asin))
                    inserted_product_links += 1

                # flush по батчу
                if len(products_batch) >= BATCH_SIZE:
                    batch_no += 1

                    # сначала коммитим продукты и категории
                    flush_batch(
                        conn=conn,
                        cur=cur,
                        products_batch=products_batch,
                        categories_to_upsert=categories_to_upsert,
                        product_categories_batch=[],
                        product_links_batch=product_links_batch,
                        category_cache=category_cache,
                        batch_no=batch_no,
                    )

                    # после вставки новых категорий можно собрать category_id для тех путей,
                    # которые раньше отсутствовали в кэше
                    additional_product_categories = []
                    start_index = max(0, index + 1 - len(products_batch))
                    batch_rows = df.iloc[start_index:index + 1]

                    for _, batch_row in batch_rows.iterrows():
                        batch_product_id = clean_int(batch_row.get("id"))
                        batch_asin = clean_text(batch_row.get("asin"))
                        if batch_product_id is None or batch_asin is None:
                            continue

                        batch_category_paths = split_categories(batch_row.get("categories"))
                        for category_path in batch_category_paths:
                            category_id = category_cache.get(category_path)
                            if category_id is not None:
                                additional_product_categories.append((batch_product_id, category_id))

                    # отдельный быстрый insert только связей product_categories
                    if additional_product_categories:
                        execute_values(
                            cur,
                            """
                            INSERT INTO product_categories (product_id, category_id)
                            VALUES %s
                            ON CONFLICT DO NOTHING
                            """,
                            additional_product_categories,
                            page_size=1000,
                        )
                        conn.commit()

                    logging.info(
                        "Прогресс: %s/%s строк обработано",
                        index + 1,
                        total_rows
                    )

                    products_batch.clear()
                    categories_to_upsert.clear()
                    product_categories_batch.clear()
                    product_links_batch.clear()

            # финальный flush
            if products_batch or categories_to_upsert or product_links_batch:
                batch_no += 1

                flush_batch(
                    conn=conn,
                    cur=cur,
                    products_batch=products_batch,
                    categories_to_upsert=categories_to_upsert,
                    product_categories_batch=[],
                    product_links_batch=product_links_batch,
                    category_cache=category_cache,
                    batch_no=batch_no,
                )

                additional_product_categories = []
                for _, row in df.tail(len(products_batch)).iterrows():
                    product_id = clean_int(row.get("id"))
                    asin = clean_text(row.get("asin"))
                    if product_id is None or asin is None:
                        continue

                    category_paths = split_categories(row.get("categories"))
                    for category_path in category_paths:
                        category_id = category_cache.get(category_path)
                        if category_id is not None:
                            additional_product_categories.append((product_id, category_id))

                if additional_product_categories:
                    with conn.cursor() as cur2:
                        execute_values(
                            cur2,
                            """
                            INSERT INTO product_categories (product_id, category_id)
                            VALUES %s
                            ON CONFLICT DO NOTHING
                            """,
                            additional_product_categories,
                            page_size=1000,
                        )
                    conn.commit()

        logging.info("Загрузка завершена успешно")
        logging.info("Сохранено/обновлено товаров: %s", inserted_products)
        logging.info("Подготовлено связей product_categories: %s", inserted_product_categories)
        logging.info("Подготовлено связей product_links: %s", inserted_product_links)
        logging.info("Пропущено строк: %s", skipped_rows)

    except Exception as e:
        conn.rollback()
        logging.exception("Ошибка при загрузке данных: %s", e)
        raise

    finally:
        conn.close()
        logging.info("Соединение с БД закрыто")


if __name__ == "__main__":
    load_products("products.csv")