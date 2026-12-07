#!/usr/bin/env python3
"""Проверка скидки на Prokudent (rossmann.pl) с уведомлением в Telegram."""

import os
import re
from decimal import Decimal

import requests
from bs4 import BeautifulSoup

URL = "https://www.rossmann.pl/Produkt/Nici-dentystyczne-i-flossery/Prokudent-uchwyty-z-nicia-dentystyczna-40-szt,293272,13165"

REGULAR_PRICE = Decimal("7.49")  # запасной критерий, если блок «30 дней» не найден

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "pl-PL,pl;q=0.9",
}


def fmt(d):
    return f"{d:.2f}".replace(".", ",")


def to_decimal(value):
    return Decimal(value.replace(",", ".")) if value else None


def get_price():
    r = requests.get(URL, headers=HEADERS, timeout=30)
    r.raise_for_status()

    soup = BeautifulSoup(r.text, "html.parser")
    text = soup.get_text(" ", strip=True)

    def find(pattern):
        m = re.search(pattern, text, re.I)
        return to_decimal(m.group(1)) if m else None

    # Текущая цена: мета-тег надёжнее, чем первая цена в тексте страницы
    meta = (
        soup.find("meta", attrs={"property": "product:price:amount"})
        or soup.find("meta", attrs={"name": "product:price:amount"})
    )
    current = to_decimal(meta["content"]) if meta and meta.get("content") else None
    if current is None:
        current = find(r"(\d+,\d{2})\s*zł")

    # Официальная минимальная цена за 30 дней (показывается только при акции)
    lowest = find(r"Najniższa cena z (?:ostatnich )?30 dni przed obniżką[:\s]*(\d+,\d{2})")

    print("Все цены в тексте страницы:", re.findall(r"\d+,\d{2}\s*zł", text)[:10])
    return current, lowest


def send(text):
    requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        json={
            "chat_id": CHAT_ID,
            "text": text,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,
        },
        timeout=30,
    ).raise_for_status()


def main():
    price, lowest = get_price()

    if price is None:
        raise RuntimeError("Цена не найдена")

    print(f"Цена: {price} zł")
    print(f"Минимальная за 30 дней: {lowest if lowest else 'не найдена'}")

    confirmed = lowest is not None and price < lowest
    fallback = lowest is None and price < REGULAR_PRICE

    if confirmed or fallback:
        old = lowest or REGULAR_PRICE
        send(
            f"[Prokudent]({URL})\n"
            f"Цена: {fmt(price)} zł\n"
            f"Старая цена: {fmt(old)} zł\n"
            f"[Открыть товар]({URL})"
        )
        print("Скидка! Уведомление отправлено")
    else:
        print("Скидки нет")


if __name__ == "__main__":
    main()
