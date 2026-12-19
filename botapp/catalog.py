# -*- coding: utf-8 -*-
"""Каталог демо-магазина. Замените товары на свои — всё остальное подцепится само."""

CATEGORIES = {
    "coffee": {
        "title": "☕ Кофе",
        "products": {
            "espresso": {"name": "Эспрессо", "price": 150, "desc": "Крепкий и насыщенный, 30 мл"},
            "cappuccino": {"name": "Капучино", "price": 250, "desc": "Классика с молочной пенкой, 300 мл"},
            "raf": {"name": "Раф «Солёная карамель»", "price": 290, "desc": "Сливочный и нежный, 350 мл"},
        },
    },
    "dessert": {
        "title": "🍰 Десерты",
        "products": {
            "cheesecake": {"name": "Чизкейк", "price": 320, "desc": "Нью-йорк, запечённый"},
            "brownie": {"name": "Брауни", "price": 260, "desc": "Тёплый, с грецким орехом"},
            "makaron": {"name": "Макарон (набор 4 шт)", "price": 380, "desc": "Ассорти вкусов недели"},
        },
    },
    "merch": {
        "title": "🎁 Мерч",
        "products": {
            "cup": {"name": "Кружка фирменная", "price": 690, "desc": "Керамика, 350 мл"},
            "sweatshirt": {"name": "Свитшот", "price": 2490, "desc": "Хлопок, размеры S–XXL"},
            "beans": {"name": "Зерно 250 г", "price": 850, "desc": "Свежая обжарка, Эфиопия"},
        },
    },
}


def categories():
    return {cid: c["title"] for cid, c in CATEGORIES.items()}


def products(cat_id):
    return CATEGORIES.get(cat_id, {}).get("products", {})


def product(cat_id, prod_id):
    return products(cat_id).get(prod_id)
