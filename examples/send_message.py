from zca import ThreadType, Zalo

api = Zalo().login(
    {
        "imei": "your-imei",
        "cookie": [{"name": "zpw_sek", "value": "your-cookie", "domain": "chat.zalo.me", "path": "/"}],
        "userAgent": "Mozilla/5.0",
    }
)

api.sendMessage("Hello from zca-py", "user-id", ThreadType.User)
