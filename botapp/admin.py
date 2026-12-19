# -*- coding: utf-8 -*-
"""Админ-панель: статистика, заказы, рассылка."""
import json
import logging

from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler

from . import db, keyboards
from .handlers import ADMIN_IDS

log = logging.getLogger(__name__)

BROADCAST_TEXT = 0


def _is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


async def admin_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _is_admin(update.effective_user.id):
        return
    await update.message.reply_text("🔐 *Админ-панель*", reply_markup=keyboards.admin_kb(),
                                    parse_mode="Markdown")


async def admin_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if not _is_admin(q.from_user.id):
        await q.answer("Нет доступа", show_alert=True)
        return
    action = q.data.split(":", 1)[1]

    if action == "stats":
        s = db.stats()
        await q.answer()
        await q.edit_message_text(
            f"📊 *Статистика*\n\n"
            f"Пользователей: {s['users']}\n"
            f"Заказов всего: {s['orders']}\n"
            f"Новых (в обработке): {s['new_orders']}\n"
            f"Выручка (оплаченные): {s['revenue']} ₽",
            reply_markup=keyboards.admin_kb(), parse_mode="Markdown")

    elif action == "new":
        await q.answer()
        orders = db.list_orders(status="new")
        if not orders:
            await q.edit_message_text("Новых заказов нет 🎉",
                                      reply_markup=keyboards.admin_kb())
            return
        await q.edit_message_text(f"Новых заказов: {len(orders)} — отправляю списком…")
        for o in orders:
            items = "\n".join(f"• {v['name']} × {v['qty']}"
                              for v in json.loads(o["items"]).values())
            await context.bot.send_message(
                q.from_user.id,
                f"🆕 *Заказ №{o['id']}* ({'оплачен' if o['paid'] else 'не оплачен'})\n"
                f"{items}\nИтого: {o['total']} ₽\n"
                f"Имя: {o['name']}\nТелефон: {o['phone']}\nКомментарий: {o['comment']}",
                reply_markup=keyboards.order_admin_kb(o["id"]), parse_mode="Markdown")

    elif action == "done":
        await q.answer("Заказ выполнен ✅")
        order_id = int(q.data.split(":")[2])
        db.set_order_status(order_id, "done")
        await q.edit_message_text(q.message.text + "\n\n✅ ВЫПОЛНЕН")

    elif action == "broadcast":
        await q.answer()
        await q.edit_message_text(
            "📢 Отправьте текст рассылки следующим сообщением (или /cancel для отмены).")
        return BROADCAST_TEXT

    else:
        await q.answer()


async def broadcast_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    sent, failed = 0, 0
    for uid in db.all_user_ids():
        try:
            await context.bot.send_message(uid, f"📢 {text}")
            sent += 1
        except Exception as e:  # noqa: BLE001
            failed += 1
            log.info("Рассылка: не доставлено %s: %s", uid, e)
    await update.message.reply_text(f"Готово: отправлено {sent}, не доставлено {failed}.",
                                    reply_markup=keyboards.admin_kb())
    return ConversationHandler.END


async def broadcast_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Рассылка отменена.", reply_markup=keyboards.admin_kb())
    return ConversationHandler.END
