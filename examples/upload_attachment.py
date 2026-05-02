from zca import Zalo

api = Zalo({"imageMetadataGetter": lambda path: {"width": 100, "height": 100, "size": 1024}}).login(
    {
        "imei": "your-imei",
        "cookie": [{"name": "zpw_sek", "value": "your-cookie", "domain": "chat.zalo.me", "path": "/"}],
        "userAgent": "Mozilla/5.0",
    }
)

api.sendMessage({"msg": "photo", "attachments": "photo.png"}, "thread-id")
