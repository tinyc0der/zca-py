from zca import Zalo

api = Zalo().login(
    {
        "imei": "your-imei",
        "cookie": [{"name": "zpw_sek", "value": "your-cookie", "domain": "chat.zalo.me", "path": "/"}],
        "userAgent": "Mozilla/5.0",
    }
)


def echo(message):
    api.sendMessage(message.content if isinstance(message.content, str) else "received", message.threadId, message.type)


api.listener.on("message", echo)
api.listener.start()
