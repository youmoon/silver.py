# silver.py

Unofficial Python API wrapper for Silver Palace (Elementa Games).

## Installation

Built with uv and Python 3.12.

```bash
uv sync
```

## Quick Start

```python
from silverpalace import SilverClient

client = SilverClient(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

print(client.get_roles())
print(client.redeem_code("YOUR_GIFT_CODE"))
```
