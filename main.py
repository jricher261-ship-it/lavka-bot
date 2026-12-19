# -*- coding: utf-8 -*-
"""Точка входа: python main.py"""
import logging
import os
import sys

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s: %(message)s",
)


def _require_env(name):
    value = os.environ.get(name, "").strip()
    if not value:
        sys.exit(
            f"\nНе найдена переменная {name}.\n"
            f"Создай файл .env рядом с main.py (образец — .env.example) "
            f"и впиши туда {name}=значение.\n"
            f"Секреты только в .env, в код ничего не вставлять."
        )
    return value


def main():
    from telegram import Update
    from telegram.ext import (
        Application,
        CallbackQueryHandler,
        CommandHandler,
        ConversationHandler,
        MessageHandler,
        PreCheckoutQueryHandler,
        filters,
    )

    from botapp import admin, db, handlers
    from botapp.handlers import ASK_COMMENT, ASK_NAME, ASK_PHONE

    _require_env("TELEGRAM_BOT_TOKEN")
    db.init()

    app = Application.builder().token(os.environ["TELEGRAM_BOT_TOKEN"]).build()

    app.add_handler(CommandHandler("start", handlers.start))
    app.add_handler(CommandHandler("help", handlers.help_cmd))
    app.add_handler(CommandHandler("admin", admin.admin_cmd))

    # Оформление заказа (диалог)
    order_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(handlers.checkout_cb, pattern=r"^checkout$")],
        states={
            ASK_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.ask_phone)],
            ASK_PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.ask_comment)],
            ASK_COMMENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.confirm_order)],
        },
        fallbacks=[CommandHandler("cancel", handlers.cancel)],
        allow_reentry=True,
    )
    app.add_handler(order_conv)

    # Рассылка (диалог, вход из админ-панели)
    broadcast_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(admin.admin_cb, pattern=r"^adm:broadcast$")],
        states={
            admin.BROADCAST_TEXT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, admin.broadcast_text)
            ],
        },
        fallbacks=[CommandHandler("cancel", admin.broadcast_cancel)],
    )
    app.add_handler(broadcast_conv)

    # Оплата
    app.add_handler(CallbackQueryHandler(handlers.pay_cb, pattern=r"^pay:\d+$"))
    app.add_handler(CallbackQueryHandler(handlers.cod_cb, pattern=r"^cod:\d+$"))
    app.add_handler(PreCheckoutQueryHandler(handlers.pre_checkout))
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, handlers.paid))

    # Остальные колбэки
    app.add_handler(CallbackQueryHandler(handlers.add_cb, pattern=r"^add:"))
    app.add_handler(CallbackQueryHandler(handlers.dec_cb, pattern=r"^dec:"))
    app.add_handler(CallbackQueryHandler(handlers.clear_cb, pattern=r"^clear$"))
    app.add_handler(CallbackQueryHandler(handlers.myorders_cb, pattern=r"^myorders$"))
    app.add_handler(CallbackQueryHandler(handlers.help_cb, pattern=r"^help$"))
    app.add_handler(CallbackQueryHandler(handlers.menu_cb, pattern=r"^menu$"))
    app.add_handler(CallbackQueryHandler(handlers.product_cb, pattern=r"^prod:"))
    app.add_handler(CallbackQueryHandler(handlers.category_cb, pattern=r"^cat:"))
    app.add_handler(CallbackQueryHandler(handlers.cart_cb, pattern=r"^cart$"))
    app.add_handler(CallbackQueryHandler(handlers.catalog_cb, pattern=r"^catalog$"))
    app.add_handler(CallbackQueryHandler(admin.admin_cb, pattern=r"^adm:"))

    logging.getLogger(__name__).info("Бот запущен. Жду покупателей…")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
