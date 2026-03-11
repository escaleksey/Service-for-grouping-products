import csv
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


#BASE_URL = "https://www.ozon.ru"  # если парсишь озон
BASE_URL = "https://www.dns-shop.ru"  # если парсишь DNS (по твоему примеру классов)

HEADERS = {
    # обычный User-Agent (без fake-useragent)
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
}


def fetch_html(url: str, retries: int = 3, timeout: int = 20) -> str:
    """
    Загружает HTML страницы. Делает несколько попыток.
    Если сайт отдаёт antibot/403 — бросает исключение с диагностикой.
    """
    with requests.Session() as s:
        s.headers.update(HEADERS)

        last_err = None
        for attempt in range(1, retries + 1):
            try:
                resp = s.get(url, timeout=timeout, allow_redirects=True)

                # Диагностика
                if resp.status_code in (403, 429):
                    raise RuntimeError(f"Доступ запрещён: HTTP {resp.status_code}")
                resp = s.get(url, timeout=timeout, allow_redirects=True)
                print("HTTP:", resp.status_code)
                print("Final URL:", resp.url)
                print("Server:", resp.headers.get("Server"))
                print("WWW-Authenticate:", resp.headers.get("WWW-Authenticate"))
                print("Content-Type:", resp.headers.get("Content-Type"))
                print("First 200 chars:", resp.text[:200])
                html = resp.text

                # Иногда antibot приходит с 200, поэтому проверяем текст/заголовок косвенно
                # (это эвристика; под свой случай можно расширить)
                if "Antibot" in html or "captcha" in html.lower():
                    raise RuntimeError("Похоже на antibot/captcha страницу (даже если HTTP 200).")

                return html

            except Exception as e:
                last_err = e
                if attempt < retries:
                    time.sleep(2 * attempt)  # backoff
                else:
                    raise RuntimeError(f"Не удалось скачать страницу после {retries} попыток: {e}") from e

        # на всякий случай
        raise RuntimeError(str(last_err))


def parse_links_from_html(html: str) -> list[str]:
    """
    Парсит ссылки на товары.
    ВАЖНО: селектор нужно подставить под реальный HTML, который ты получаешь.
    """
    soup = BeautifulSoup(html, "lxml")

    links: list[str] = []

    # ВАРИАНТ 1: как в твоём примере (похоже на DNS): a.catalog-product__name
    for a in soup.select("a.catalog-product__name"):
        href = a.get("href")
        if href:
            links.append(urljoin(BASE_URL, href))

    # ВАРИАНТ 2: запасной — если хочешь брать любые product-ссылки
    # (осторожно: может собрать мусор)
    # for a in soup.find_all("a", href=True):
    #     href = a["href"]
    #     if "/product/" in href:
    #         links.append(urljoin(BASE_URL, href))

    # уберём дубликаты, сохраняя порядок
    uniq = []
    seen = set()
    for x in links:
        if x not in seen:
            uniq.append(x)
            seen.add(x)

    return uniq


def save_links_to_csv(links: list[str], filename: str = "links.csv") -> None:
    with open(filename, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["link"])
        for link in links:
            w.writerow([link])


def main():
    url = "https://www.dns-shop.ru/catalog/"
    html = fetch_html(url)
    links = parse_links_from_html(html)

    print("Найдено ссылок:", len(links))
    if links[:5]:
        print("Примеры:", *links[:5], sep="\n")

    save_links_to_csv(links, "ozon_links.csv")
    print("Сохранено в ozon_links.csv")


if __name__ == "__main__":
    main()