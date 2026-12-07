#!/usr/bin/env python3
"""Бот проверяет цену Prokudent на rossmann.pl и шлёт в Telegram сообщение, если есть скидка.

Запуск:
    pip install requests
    export TELEGRAM_BOT_TOKEN="123456:ABC..."
    export TELEGRAM_CHAT_ID="123456789"
    python rssman_bot.py
"""
import os
import re

import requests

URL = ("https://www.rossmann.pl/Produkt/Nici-dentystyczne-i-flossery/"
       "Prokudent-uchwyty-z-nicia-dentystyczna-40-szt,293272,13165")
BRAND_URL = "https://www.rossmann.pl/marka/Prokudent,6062"

REGULAR_PRICE = 10 #7.49          # обычная цена; всё что ниже = скидка

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"),
    "Accept-Language": "pl-PL,pl;q=0.9",
}


def get_price() -> float:
    html = requests.get(URL, headers=HEADERS, timeout=30).text

    # 1) мета-тег <meta property="product:price:amount" content="7.49">
    m = re.search(r'product:price:amount["\']?\s+content=["\']([\d.,]+)', html) \
        or re.search(r'content=["\']([\d.,]+)["\']\s+(?:property|name)=["\']product:price:amount', html)
    if m:
        return float(m.group(1).replace(",", "."))

    # 2) запасной вариант: первая цена вида "7,49 zł" на странице
    m = re.search(r'(\d+,\d{2})\s*zł', html)
    if m:
        return float(m.group(1).replace(",", "."))

    raise RuntimeError("Не удалось найти цену на странице")


def send(text: str) -> None:
    r = requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        json={"chat_id": CHAT_ID, "text": text, "parse_mode": "Markdown",
              "disable_web_page_preview": True},
        timeout=30,
    )
    r.raise_for_status()


def main() -> None:
    price = get_price()
    print(f"Текущая цена: {price:.2f} zł")

    if price < REGULAR_PRICE:
        price_str = f"{price:.2f}".replace(".", ",") + " zł"
        send(f"[Prokudent]({BRAND_URL}) Uchwyty z nicią dentystyczną {price_str}")
        print("Скидка — сообщение отправлено")
    else:
        print("Скидки нет")


if __name__ == "__main__":
    main()
