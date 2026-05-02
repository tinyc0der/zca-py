# zca-py

Unofficial Zalo API for Python, targeting compatibility with `zca-js` v2.1.2.

## Install

```bash
python -m pip install -e ".[test,dev,image]"
```

## Cookie login

```python
from zca import Zalo

zalo = Zalo({"logging": True})
api = zalo.login({
    "imei": "your-imei",
    "cookie": [{"name": "zpw_sek", "value": "...", "domain": "chat.zalo.me", "path": "/"}],
    "userAgent": "Mozilla/5.0 ...",
})

api.sendMessage("Hello", "thread-id")
```

## QR login

```python
from zca import Zalo

api = Zalo().loginQR(callback=lambda event: print(event))
```

## Listener

```python
api.listener.on("message", lambda message: print(message.threadId, message.content))
api.listener.start()
```

## Attachments

Path-based image upload requires an `imageMetadataGetter` option, matching `zca-js`. You may also pass bytes with filename and metadata:

```python
api.sendMessage(
    {"msg": "photo", "attachments": {"data": b"...", "filename": "a.png", "metadata": {"width": 1, "height": 1, "totalSize": 3}}},
    "thread-id",
)
```

Live tests are opt-in and must use local ignored credentials or environment variables; never commit real Zalo credentials.
