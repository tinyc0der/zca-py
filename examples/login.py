from zca import Zalo

credentials = {
    "imei": "your-imei",
    "cookie": [{"name": "zpw_sek", "value": "your-cookie", "domain": "chat.zalo.me", "path": "/"}],
    "userAgent": "Mozilla/5.0",
}

api = Zalo().login(credentials)
print(api.getOwnId())
