# silverpalace

『실버 팰리스』(Silver Palace, Elementa Games) 웹 API를 `genshin.py` 스타일로 감싼 비공식 Python 래퍼입니다.

## 설치

[`uv`](https://docs.astral.sh/uv/) 기준으로 설정돼 있습니다 (`.python-version`: Python 3.12).

```bash
uv sync
```

## 동작 구조

1. **ECDH + AES-GCM (`crypto.py`)**: 웹 SDK 번들(`dist-WqIB8L4E.js`)과 동일하게 요청마다 임시 P-256 키쌍을 만들어 `Lys-Client-Pub` 헤더에 싣고, 내장 서버 공개키(`Xo`)와 ECDH → SHA-256 해시로 `sharedKey`를 만든 뒤 AES-256-GCM(앞 12바이트 IV)으로 암복호화합니다.
2. **쿠키 자동 유지 (`client.py` / `async_client.py`)**: `requests.Session`(동기 `Client`) 또는 `httpx.AsyncClient`(비동기 `AsyncClient`)로 `Set-Cookie` 갱신(`passportLogin` 30일 슬라이딩 만료)을 자동 반영하고, 도메인·경로·만료시각(`expires`)·`secure`를 그대로 `cookies.json`에 저장/복원하며, 컨텍스트 종료 시/요청마다 저장합니다.
3. **API 3단계 흐름**:
   - `fetch_current_token()` → `POST https://login.elementagames.com/v3/api/v3/fetchCurrentToken` (암호화)
   - `get_roles()` → `POST https://login.elementagames.com/v3/api/v3/passport/role/query` (암호화, `Lys-DcAppId: sdk_jssdken_prod`)
   - `redeem_code(code)` → `POST https://silverpalace.elementagames.com/server/index.php/gift/exchange` (평문 JSON)
   - `get_gift_history(page=1)` → `POST https://silverpalace.elementagames.com/server/index.php/gift/history` (평문 JSON)

## 사용 예시

```python
from silverpalace import Client

# 최초 1회: 브라우저에서 복사한 쿠키로 시작
with Client.from_cookie_file("cookies.json") as client:
    client.set_cookies(
        passport_login="YOUR_PASSPORT_LOGIN",
        device_id="YOUR_HE_PASSPORT_DEVICE_ID",
    )

    token = client.fetch_current_token()
    roles = client.get_roles()
    print(roles)

    result = client.redeem_code("SILVERPALACE1214")
    print(result)

    history = client.get_gift_history(page=1)
    print(history)
```

### 비동기 (`AsyncClient`)

동일한 인터페이스와 동작을 `httpx.AsyncClient` 기반의 `AsyncClient`로도 쓸 수 있습니다.

```python
import asyncio

from silverpalace import AsyncClient


async def main() -> None:
    async with AsyncClient.from_cookie_file("cookies.json") as client:
        client.set_cookies(
            passport_login="YOUR_PASSPORT_LOGIN",
            device_id="YOUR_HE_PASSPORT_DEVICE_ID",
        )

        token = await client.fetch_current_token()
        roles = await client.get_roles()
        print(roles)

        result = await client.redeem_code("SILVERPALACE1214")
        print(result)

        history = await client.get_gift_history(page=1)
        print(history)


asyncio.run(main())
```

예시를 `example.py`로 저장해 실행할 때는 아래처럼 `uv run`을 사용합니다.

```bash
uv run python example.py
```

> `cookies.json`에는 장기 로그인 세션이 들어가므로 절대 외부에 공유하거나 Git에 커밋하지 마세요.
