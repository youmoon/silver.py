# silverpalace

『실버 팰리스』(Silver Palace, Elementa Games) 웹 API를 `genshin.py` 스타일로 감싼 비공식 Python 래퍼입니다.

- 동기 클라이언트: **`SilverClient`** (`requests.Session` 기반)
- 비동기 클라이언트: **`SilverAsyncClient`** (`httpx.AsyncClient` 기반)

두 클래스 모두 공통 로직(`silverpalace/_base.py`)을 공유하며, `with` / `async with` 문이나 `set_cookies()` 호출 없이 생성할 때 쿠키를 바로 넘겨 쓰면 됩니다.

## 설치

[`uv`](https://docs.astral.sh/uv/) 기준으로 설정돼 있습니다 (`.python-version`: Python 3.12).

```bash
uv sync
```

## 빠른 시작 (`SilverClient` — 동기)

```python
from silverpalace import SilverClient

client = SilverClient(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
    # 선물 페이지(실버 팰리스 웹사이트) 세션도 필요하면 함께 넘깁니다.
    silver_website_session="YOUR_SILVER_WEBSITE_SESSION",
)

token = client.fetch_current_token()
roles = client.get_roles()
print(roles)

result = client.redeem_code("SILVERPALACE1214")
print(result)

history = client.get_gift_history(page=1)
print(history)

client.close()  # 선택적 정리 (안 해도 요청 결과·쿠키 저장에는 영향 없음)
```

## 빠른 시작 (`SilverAsyncClient` — 비동기)

```python
import asyncio

from silverpalace import SilverAsyncClient


async def main() -> None:
    client = SilverAsyncClient(
        passport_login="YOUR_PASSPORT_LOGIN",
        device_id="YOUR_HE_PASSPORT_DEVICE_ID",
        # 선물 페이지(실버 팰리스 웹사이트) 세션도 필요하면 함께 넘깁니다.
        silver_website_session="YOUR_SILVER_WEBSITE_SESSION",
    )

    token = await client.fetch_current_token()
    roles = await client.get_roles()
    print(roles)

    result = await client.redeem_code("SILVERPALACE1214")
    print(result)

    history = await client.get_gift_history(page=1)
    print(history)

    await client.aclose()  # 선택적 정리 (안 해도 요청 결과·쿠키 저장에는 영향 없음)


asyncio.run(main())
```

- `SilverClient`, `SilverAsyncClient` 모두 `silverpalace`에서 import할 수 있습니다.
- `cookies={"passportLogin": "...", "he_passport_device_id": "..."}`처럼 매핑으로 한 번에 넘길 수도 있습니다.
- `device_id`는 `he_passport_device_id` 쿠키로 저장됩니다.

## 선택 기능: 컨텍스트 매니저와 `cookie_file` 자동 저장

`cookie_file`을 지정하면 요청마다 `Set-Cookie` 갱신분(특히 `passportLogin`의 30일 슬라이딩 만료)이 자동으로 JSON 파일에 저장되므로, 컨텍스트 매니저 없이 쓰더라도 세션이 이어집니다. `with` / `async with`는 종료 시 저장과 정리를 함께 해 주는 선택적 편의 기능입니다.

```python
import asyncio

from silverpalace import SilverAsyncClient


async def main() -> None:
    # cookie_file만 지정하고 컨텍스트 매니저 없이 사용
    client = SilverAsyncClient(
        passport_login="YOUR_PASSPORT_LOGIN",
        device_id="YOUR_HE_PASSPORT_DEVICE_ID",
        cookie_file="cookies.json",
    )
    try:
        roles = await client.get_roles()
        print(roles)
    finally:
        await client.aclose()  # 선택적 정리

    # 다음 실행부터는 저장된 cookies.json을 그대로 불러와 사용
    client = SilverAsyncClient.from_cookie_file("cookies.json")
    try:
        roles = await client.get_roles()
    finally:
        await client.aclose()


asyncio.run(main())
```

컨텍스트 매니저를 쓰면 종료 시 저장·정리를 자동으로 해 줍니다.

```python
import asyncio

from silverpalace import SilverAsyncClient, SilverClient


async def async_main() -> None:
    async with SilverAsyncClient(
        passport_login="YOUR_PASSPORT_LOGIN",
        device_id="YOUR_HE_PASSPORT_DEVICE_ID",
        cookie_file="cookies.json",
    ) as client:
        roles = await client.get_roles()
        print(roles)


def sync_main() -> None:
    with SilverClient.from_cookie_file("cookies.json") as client:
        roles = client.get_roles()
        print(roles)


asyncio.run(async_main())
sync_main()
```

예시를 `example.py`로 저장해 실행할 때는 아래처럼 `uv run`을 사용합니다.

```bash
uv run python example.py
```

> `cookies.json`에는 장기 로그인 세션이 들어가므로 절대 외부에 공유하거나 Git에 커밋하지 마세요.

## 동작 구조

1. **ECDH + AES-GCM (`crypto.py`)**: 웹 SDK 번들(`dist-WqIB8L4E.js`)과 동일하게 요청마다 임시 P-256 키쌍을 만들어 `Lys-Client-Pub` 헤더에 싣고, 내장 서버 공개키(`Xo`)와 ECDH → SHA-256 해시로 `sharedKey`를 만든 뒤 AES-256-GCM(앞 12바이트 IV)으로 암복호화합니다.
2. **공통 기반 (`_base.py`)**: 상수, 쿠키 도메인 규칙과 `http.cookiejar.CookieJar` 기반 `save_cookies` / `load_cookies`, `_BaseSilverClient`(공통 `__init__` 속성, `from_cookie_file`, `set_cookies`, `_get_device_id`), 요청 헤더·페이로드 빌더, 응답 파서·에러 검증을 모아 두었습니다. `client.py`(`SilverClient`)와 `async_client.py`(`SilverAsyncClient`)는 전송 계층(`requests.Session` vs `httpx.AsyncClient`)과 sync/async 메서드 껍데기만 담당합니다.
3. **쿠키 자동 유지 (`client.py` / `async_client.py` + `_base.py`)**: `requests.Session`(동기 `SilverClient`) 또는 `httpx.AsyncClient`(비동기 `SilverAsyncClient`)로 `Set-Cookie` 갱신(`passportLogin` 30일 슬라이딩 만료)을 자동 반영하고, 도메인·경로·만료시각(`expires`)·`secure`를 그대로 `cookies.json`에 저장/복원하며, `cookie_file`이 있으면 요청마다 저장합니다.
4. **API 3단계 흐름**:
   - `fetch_current_token()` → `POST https://login.elementagames.com/v3/api/v3/fetchCurrentToken` (암호화)
   - `get_roles()` → `POST https://login.elementagames.com/v3/api/v3/passport/role/query` (암호화, `Lys-DcAppId: sdk_jssdken_prod`)
   - `redeem_code(code)` → `POST https://silverpalace.elementagames.com/server/index.php/gift/exchange` (평문 JSON)
   - `get_gift_history(page=1)` → `POST https://silverpalace.elementagames.com/server/index.php/gift/history` (평문 JSON)
