# -*- coding: utf-8 -*-
"""Пользовательская часть: каталог, корзина, оформление заказа, оплата."""
import json
import logging
import os
import re

from telegram import LabeledPrice, Update
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
)

from . import db, keyboards
from .catalog import categories, product

log = logging.getLogger(__name__)

SHOP_NAME = os.getenv("SHOP_NAME", "Лавка")
ADMIN_IDS = [int(x) for x in re.split(r"[,\s]+", os.getenv("ADMIN_IDS", "")) if x.strip().isdigit()]
PROVIDER_TOKEN = os.getenv("PROVIDER_TOKEN", "").strip()  # токен Telegram Payments (необязательно)

# Состояния диалога оформления заказа
(ASK_NAME, ASK_PHONE, ASK_COMMENT) = range(3)

HELP_TEXT = (
    "❓ *Помощь*\n\n"
    "• *Каталог* — листайте товары и добавляйте в корзину.\n"
    "• *Корзина* — посмотреть и изменить состав, оформить заказ.\n"
    "• При оформлении укажите имя, телефон и комментарий.\n"
    "• Оплата онлайн (если подключена) или при получении.\n"
    "• Команда /cancel отменяет оформление заказа на любом шаге."
)


def fmt_cart(items):
    lines, total = [], 0
    for it in items.values():
        s = it["price"] * it["qty"]
        total += s
        lines.append(f"• {it['name']} × {it['qty']} — {s} ₽")
    return "\n".join(lines), total


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db.add_user(user.id, user.username, user.full_name)
    await update.message.reply_text(
        f"👋 Добро пожаловать в *{SHOP_NAME}*!\n\n"
        "Здесь можно посмотреть каталог, собрать корзину и оформить заказ парой нажатий.",
        reply_markup=keyboards.main_menu(),
        parse_mode="Markdown",
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP_TEXT, parse_mode="Markdown",
                                    reply_markup=keyboards.main_menu())


async def menu_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()
    await update.callback_query.edit_message_text(
        f"🏠 Главное меню *{SHOP_NAME}*", reply_markup=keyboards.main_menu(),
        parse_mode="Markdown")


async def help_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()
    await update.callback_query.edit_message_text(
        HELP_TEXT, reply_markup=keyboards.main_menu(), parse_mode="Markdown")


async def catalog_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()
    await update.callback_query.edit_message_text(
        "🛍 Выберите категорию:", reply_markup=keyboards.catalog_kb())


async def category_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    cat_id = q.data.split(":", 1)[1]
    await q.edit_message_text(
        f"{categories()[cat_id]}\nВыберите товар:", reply_markup=keyboards.products_kb(cat_id))


async def product_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    _, cat_id, prod_id = q.data.split(":")
    p = product(cat_id, prod_id)
    await q.edit_message_text(
        f"*{p['name']}*\n_{p['desc']}_\nЦена: *{p['price']} ₽*",
        reply_markup=keyboards.product_kb(cat_id, prod_id), parse_mode="Markdown")


def _cart(context):
    return context.user_data.setdefault("cart", {})


async def add_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer("Добавлено ✅")
    _, cat_id, prod_id = q.data.split(":")
    p = product(cat_id, prod_id)
    cart = _cart(context)
    if prod_id in cart:
        cart[prod_id]["qty"] += 1
    else:
        cart[prod_id] = {"name": p["name"], "price": p["price"], "qty": 1}
    await q.edit_message_text(
        f"*{p['name']}* — в корзине: {cart[prod_id]['qty']} шт.",
        reply_markup=keyboards.product_kb(cat_id, prod_id), parse_mode="Markdown")


async def cart_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    cart = _cart(context)
    if not cart:
        await q.edit_message_text("🛒 Корзина пуста. Загляните в каталог!",
                                  reply_markup=keyboards.main_menu())
        return
    text, total = fmt_cart(cart)
    await q.edit_message_text(
        f"🛒 *Ваша корзина:*\n\n{text}\n\nИтого: *{total} ₽*",
        reply_markup=keyboards.cart_kb(cart), parse_mode="Markdown")


async def dec_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    prod_id = q.data.split(":", 1)[1]
    cart = _cart(context)
    if prod_id in cart:
        cart[prod_id]["qty"] -= 1
        if cart[prod_id]["qty"] <= 0:
            del cart[prod_id]
    if not cart:
        await q.edit_message_text("🛒 Корзина пуста.", reply_markup=keyboards.main_menu())
        return
    text, total = fmt_cart(cart)
    await q.edit_message_text(
        f"🛒 *Ваша корзина:*\n\n{text}\n\nИтого: *{total} ₽*",
        reply_markup=keyboards.cart_kb(cart), parse_mode="Markdown")


async def clear_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer("Корзина очищена")
    context.user_data["cart"] = {}
    await q.edit_message_text("🧹 Корзина очищена.", reply_markup=keyboards.main_menu())


# ---------- Оформление заказа ----------

async def checkout_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if not _cart(context):
        await q.edit_message_text("Корзина пуста — нечего оформлять.",
                                  reply_markup=keyboards.main_menu())
        return
    await q.edit_message_text("Как к вам обращаться? (имя)")
    return ASK_NAME


async def ask_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["order_name"] = update.message.text.strip()[:100]
    await update.message.reply_text("Укажите телефон для связи:")
    return ASK_PHONE


async def ask_comment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    phone = update.message.text.strip()[:30]
    if not re.search(r"[\d+][\d\s()\-]{6,}", phone):
        await update.message.reply_text("Похоже, в номере нет цифр. Попробуйте ещё раз:")
        return ASK_PHONE
    context.user_data["order_phone"] = phone
    await update.message.reply_text("Комментарий к заказу (адрес, время, пожелания) или «-»:")
    return ASK_COMMENT


async def confirm_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["order_comment"] = update.message.text.strip()[:300]
    cart = _cart(context)
    text, total = fmt_cart(cart)
    await update.message.reply_text(
        f"📋 *Проверьте заказ:*\n\n{text}\n\nИтого: *{total} ₽*\n"
        f"Имя: {context.user_data['order_name']}\n"
        f"Телефон: {context.user_data['order_phone']}",
        parse_mode="Markdown")
    # Сохраняем заказ
    order_id = db.create_order(
        update.effective_user.id, cart, total,
        context.user_data["order_name"], context.user_data["order_phone"],
        context.user_data["order_comment"],
    )
    context.user_data["last_order"] = order_id
    context.user_data["cart"] = {}
    if PROVIDER_TOKEN:
        await update.message.reply_text("Выберите способ оплаты:",
                                        reply_markup=keyboards.payment_kb(order_id))
    else:
        db.set_order_status(order_id, "done")
        await _notify_admins(context, order_id)
        await update.message.reply_text(
            f"✅ Заказ *№{order_id}* принят! Мы свяжемся с вами для подтверждения.",
            parse_mode="Markdown", reply_markup=keyboards.main_menu())
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Оформление отменено.", reply_markup=keyboards.main_menu())
    return ConversationHandler.END


async def _notify_admins(context: ContextTypes.DEFAULT_TYPE, order_id: int):
    o = db.get_order(order_id)
    items = "\n".join(f"• {v['name']} × {v['qty']}" for v in json.loads(o['items']).values())
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(
                admin_id,
                f"🆕 *Новый заказ №{order_id}*\n{items}\nИтого: {o['total']} ₽\n"
                f"Имя: {o['name']}\nТелефон: {o['phone']}\nКомментарий: {o['comment']}",
                parse_mode="Markdown")
        except Exception as e:  # noqa: BLE001
            log.warning("Не удалось уведомить админа %s: %s", admin_id, e)


# ---------- Оплата ----------

async def pay_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    order_id = int(q.data.split(":")[1])
    o = db.get_order(order_id)
    if not o:
        await q.edit_message_text("Заказ не найден.")
        return
    await context.bot.send_invoice(
        chat_id=q.from_user.id,
        title=f"Заказ №{order_id} в {SHOP_NAME}",
        description="Оплата заказа в демо-магазине",
        payload=f"order:{order_id}",
        currency="RUB",
        prices=[LabeledPrice("Сумма заказа", int(o["total"]) * 100)],
        provider_token=PROVIDER_TOKEN,
    )
    await q.edit_message_text("Счёт отправлен — оплатите его в диалоге выше ⬆️")


async def cod_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    order_id = int(q.data.split(":")[1])
    db.set_order_status(order_id, "done")
    await _notify_admins(context, order_id)
    await q.edit_message_text(
        f"✅ Заказ *№{order_id}* принят! Оплата при получении. Мы свяжемся с вами.",
        parse_mode="Markdown", reply_markup=keyboards.main_menu())


async def pre_checkout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.pre_checkout_query.answer(ok=True)


async def paid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    payload = update.message.successful_payment.invoice_payload
    order_id = int(payload.split(":", 1)[1])
    db.set_order_paid(order_id)
    db.set_order_status(order_id, "done")
    await _notify_admins(context, order_id)
    await update.message.reply_text(
        f"💰 Оплата заказа *№{order_id}* получена. Спасибо!",
        parse_mode="Markdown", reply_markup=keyboards.main_menu())


# ---------- История заказов ----------

async def myorders_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    orders = db.user_orders(q.from_user.id)
    if not orders:
        await q.edit_message_text("У вас пока нет заказов.", reply_markup=keyboards.main_menu())
        return
    import json
    lines = []
    for o in orders:
        items = json.loads(o["items"])
        short = ", ".join(v["name"] for v in items.values())
        status = "✅ выполнен" if o["status"] == "done" else "⏳ новый"
        lines.append(f"№{o['id']} — {o['total']} ₽ ({status})\n_{short}_")
    await q.edit_message_text("📦 *Ваши заказы:*\n\n" + "\n\n".join(lines),
                              reply_markup=keyboards.main_menu(), parse_mode="Markdown")
