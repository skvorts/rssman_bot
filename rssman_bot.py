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

    def get_meta(prop):
        tag = soup.find(
            "meta",
            attrs={"property": prop}
        )
        if tag and tag.get("content"):
            return to_decimal(tag["content"])
        return None

    # Акционная цена — приоритетная
    current = get_meta("product:sale_price:amount")

    # Обычная цена — если акции нет
    if current is None:
        current = get_meta("product:price:amount")

    # Резервный поиск цены в тексте
    if current is None:
        match = re.search(
            r"(\d+)\s*,\s*(\d{2})\s*zł",
            text,
            re.I
        )
        if match:
            current = Decimal(
                f"{match.group(1)}.{match.group(2)}"
            )
    # Минимальная цена за 30 дней
    lowest = None
    match = re.search(
        r"Najniższa cena z "
        r"(?:ostatnich )?30 dni przed obniżką"
        r"[:\s]*(\d+)\s*,\s*(\d{2})",
        text,
        re.I
    )
    if match:
        lowest = Decimal(
            f"{match.group(1)}.{match.group(2)}"
        )
    print("Текущая цена:", current)
    print("Минимальная за 30 дней:", lowest)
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
