# -*- coding: utf-8 -*-
"""Inline-клавиатуры бота."""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from .catalog import categories, products


def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🛍 Каталог", callback_data="catalog")],
        [InlineKeyboardButton("🛒 Корзина", callback_data="cart"),
         InlineKeyboardButton("📦 Мои заказы", callback_data="myorders")],
        [InlineKeyboardButton("❓ Помощь", callback_data="help")],
    ])


def catalog_kb():
    rows = [[InlineKeyboardButton(title, callback_data=f"cat:{cid}")]
            for cid, title in categories().items()]
    rows.append([InlineKeyboardButton("🏠 В меню", callback_data="menu")])
    return InlineKeyboardMarkup(rows)


def products_kb(cat_id):
    rows = []
    for pid, p in products(cat_id).items():
        rows.append([InlineKeyboardButton(
            f"{p['name']} — {p['price']} ₽", callback_data=f"prod:{cat_id}:{pid}")])
    rows.append([InlineKeyboardButton("⬅ К категориям", callback_data="catalog")])
    return InlineKeyboardMarkup(rows)


def product_kb(cat_id, prod_id):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ Добавить в корзину", callback_data=f"add:{cat_id}:{prod_id}")],
        [InlineKeyboardButton("⬅ К товарам", callback_data=f"cat:{cat_id}")],
    ])


def cart_kb(items):
    """items: {prod_id: {name, price, qty}} — кнопки управления по каждой позиции."""
    rows = []
    for pid, item in items.items():
        rows.append([InlineKeyboardButton(
            f"➖ {item['name']} ({item['qty']} шт)",
            callback_data=f"dec:{pid}")])
    rows.append([InlineKeyboardButton("🧹 Очистить корзину", callback_data="clear")])
    rows.append([InlineKeyboardButton("✅ Оформить заказ", callback_data="checkout")])
    rows.append([InlineKeyboardButton("🏠 В меню", callback_data="menu")])
    return InlineKeyboardMarkup(rows)


def payment_kb(order_id):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("💳 Оплатить онлайн", callback_data=f"pay:{order_id}"),
        InlineKeyboardButton("🤝 Оплата при получении", callback_data=f"cod:{order_id}"),
    ]])


def admin_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 Новые заказы", callback_data="adm:new")],
        [InlineKeyboardButton("📊 Статистика", callback_data="adm:stats")],
        [InlineKeyboardButton("📢 Рассылка", callback_data="adm:broadcast")],
    ])


def order_admin_kb(order_id):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("✏ Выполнен", callback_data=f"adm:done:{order_id}"),
    ]])
