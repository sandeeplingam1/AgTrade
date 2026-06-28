from agtrade.notifications.telegram import TelegramNotifier


def test_telegram_disabled():
    notifier = TelegramNotifier()
    assert notifier._enabled is False


def test_telegram_config():
    notifier = TelegramNotifier(bot_token="abc", chat_id="123")
    assert notifier._enabled is True


def test_telegram_send_disabled():
    import asyncio
    notifier = TelegramNotifier()
    result = asyncio.run(notifier.send("test"))
    assert result is False
