import httpx
import ssl
import certifi

# SECURE MODE (use certifi CA bundle)
ssl_context = ssl.create_default_context(cafile=certifi.where())

# INSECURE MODE (dev only)
# ssl_context = ssl._create_unverified_context()

class PatchedClient(httpx.Client):
    def __init__(self, *args, **kwargs):
        kwargs["verify"] = ssl_context
        super().__init__(*args, **kwargs)

class PatchedAsyncClient(httpx.AsyncClient):
    def __init__(self, *args, **kwargs):
        kwargs["verify"] = ssl_context
        super().__init__(*args, **kwargs)
