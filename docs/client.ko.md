# 클라이언트

클라이언트는 두 가지가 있으며 쓰는 방법은 같습니다.

| 클래스 | 임포트 | 기반 |
| --- | --- | --- |
| `Passport` | `from silverpalace import Passport` | `requests.Session` |
| `AsyncPassport` | `from silverpalace import AsyncPassport` | `httpx.AsyncClient` |

두 클라이언트의 메서드, 파라미터, 쿠키 도우미는 모두 똑같습니다.
`AsyncPassport`에서는 모든 메서드가 코루틴이라 `await`를 붙여 부르기만 하면
됩니다.

## 클라이언트 만들기

```python
Passport(
    cookies=None,
    *,
    passport_login=None,
    device_id=None,
    silver_website_session=None,
    app_id="silver",
    lang="en",
    cookie_file=None,
    auto_save_cookies=True,
    timeout=15.0,
    session=None,
)
```

실제로 자주 쓰게 되는 옵션:

- `passport_login`, `device_id` — 꼭 함께 넘겨야 하는 쿠키 쌍입니다: 브라우저의
  `passportLogin`과 `he_passport_device_id`. `silver_website_session`과 `cookies`로
  선택 쿠키나 나머지 쿠키를 넘길 수 있습니다. 얻는 방법은 [인증](authentication.md)을
  보세요.
- `cookie_file` — 쿠키를 읽어 들이고 다시 저장할 JSON 파일.
- `auto_save_cookies` — 요청마다 갱신된 쿠키를 `cookie_file`에 저장할지 (기본
  `True`).
- `lang` — 리딤 관련 호출의 기본 언어 (기본 `"en"`).
- `timeout` — 요청 타임아웃(초) (기본 `15.0`).
- `session` — 직접 만든 `requests.Session` / `httpx.AsyncClient`를 넘길 수 있습니다.
- `app_id` — 로그인 호출에 함께 보내는 애플리케이션 ID (기본 `"silver"`).

두 클라이언트 모두 기본으로 데스크톱 브라우저 `User-Agent`를 보냅니다. 직접 만든
`session`을 넘기면 그 세션에 이미 `User-Agent`가 있을 때는 그 값을 그대로 씁니다.

`from_cookie_file()`은 두 클라이언트 모두에 있는 간단한 생성자입니다.

```python
client = Passport.from_cookie_file("cookies.json")
client = Passport.from_cookie_file("cookies.json", auto_save_cookies=False, timeout=30.0)
```

## 클라이언트 사용하기

컨텍스트 매니저(`with`)는 꼭 쓸 필요가 없습니다. 클라이언트를 만든 뒤 바로 쓰고,
끝나면 `close()`를 부르면 됩니다.

```python
from silverpalace import Passport

client = Passport(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)
print(client.get_roles())
client.close()
```

`with`를 쓰면 나갈 때 `close()`가 대신 실행됩니다.

```python
from silverpalace import Passport

with Passport(cookie_file="cookies.json") as client:
    for role in client.get_roles():
        print(role.role_name, role.role_uid, role.server_id)
```

`close()`는 `auto_save_cookies`가 켜져 있고 `cookie_file`이 설정되어 있으면 쿠키를
저장한 뒤 세션을 닫습니다.

비동기 클라이언트는 `async with`와 `await`를 씁니다.

```python
import asyncio

from silverpalace import AsyncPassport


async def main() -> None:
    async with AsyncPassport(cookie_file="cookies.json") as client:
        roles = await client.get_roles()
        token = await client.fetch_current_token()
        print(token.channel_name, roles)


asyncio.run(main())
```

`await client.aclose()`는 쿠키를 저장하고 세션을 닫습니다.

`aclose()` 뒤에도 `AsyncPassport`를 계속 쓰면, 클라이언트가 직접 만든 세션은 다음
호출 때 자동으로 다시 만들어집니다. 직접 넘긴 세션(`session=...`)은 다시 만들지
않으며, 닫힌 세션을 쓰려고 하면 `RuntimeError`가 납니다.

## 쿠키 도우미

두 클라이언트가 함께 쓰는 메서드:

- `set_cookies(cookies=None, *, passport_login=None, device_id=None, silver_website_session=None)`
  — 세션의 쿠키를 추가하거나 갱신합니다. `device_id`를 설정하면 `client.udid`도
  함께 설정됩니다. `passportLogin`과 `he_passport_device_id`는
  `login.elementagames.com`에 저장되며, 같은 이름의 예전 쿠키는 대체됩니다.
- `save_cookies(path=None) -> Path` — 쿠키를 JSON 파일로 저장합니다. `path`를
  생략하면 `cookie_file`에 저장하며, 둘 다 없으면 `ValueError`가 납니다.
- `load_cookies(path=None)` — 쿠키 파일(또는 `{name: value}` 형태의 JSON)을 읽어
  적용합니다.

파일 형식은 [인증](authentication.md) 문서에 있습니다.

## 클라이언트 속성

- `client.token` — `fetch_current_token()`이 마지막으로 받은
  [`TokenInfo`](models-and-errors.md#tokeninfo), 또는 `None`.
- `client.udid` — 로그인 호출에 함께 보내는 기기 ID(`device_id=` 또는
  `he_passport_device_id` 쿠키). 브라우저의 `he_passport_device_id`를 넘기세요. 값이
  없으면 랜덤 UUID가 나가고 서비스는 `AuthError(1028,
  "PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)")`를 돌려줍니다.
- `client.passport_login` — 현재 `passportLogin` 쿠키 값. 쿠키를 설정하거나
  `update_passport()`로 갱신하면 함께 바뀝니다.
- `client.lang`, `client.app_id`, `client.timeout`, `client.cookie_file`,
  `client.auto_save_cookies` — 현재 적용된 설정.
- `client.session` — 내부의 `requests.Session` / `httpx.AsyncClient`.

## API 메서드

| 메서드 | 반환 | 가이드 |
| --- | --- | --- |
| `fetch_current_token(...)` | `TokenInfo` | [토큰 가져오기](api/fetch-current-token.md) |
| `update_passport()` | `str` 또는 `None` | [로그인 쿠키 갱신](authentication.md#refreshing-the-login-cookie) |
| `get_roles(...)` | `list[Role]` | [캐릭터 목록 보기](api/get-roles.md) |
| `redeem_code(code, ...)` | `ExchangeResult` | [리딤 코드 입력하기](api/redeem-code.md) |
| `get_gift_history(...)` | `GiftHistoryPage` | [리딤 내역 보기](api/get-gift-history.md) |
| `iter_gift_history(...)` | `Iterator[GiftRecord]` | [리딤 내역 보기](api/get-gift-history.md) |

`AsyncPassport`에서는 모두 코루틴이므로 `await`를 붙여 부릅니다.
`iter_gift_history()`는 이터레이터입니다(`AsyncPassport`에서는 `async for`).
페이지를 알아서 넘기며 `GiftRecord`를 하나씩 돌려주고, `limit`을 주면 그 개수만큼
받은 뒤 멈춥니다.

특정 캐릭터를 지정할 때는 `get_roles()`가 돌려준 `Role` 객체를 `role=`로 넘기는
것을 권장합니다(`role_id`와 `world_id`를 따로 넘기는 대신).

모든 응답 모델은 Pydantic v2 모델이라 `model_dump()`, `model_dump_json()`,
`model_validate()`를 그대로 쓸 수 있습니다 — [모델 및 오류](models-and-errors.md) 참고.

## 오류

HTTP 실패는 감싸지 않습니다. 두 클라이언트 모두 응답마다 `raise_for_status()`를
부르므로 2xx가 아닌 응답은 `requests.HTTPError`(동기) 또는
`httpx.HTTPStatusError`(비동기)로 그대로 올라옵니다. 서비스가 알려 주는 오류는
[모델 및 오류](models-and-errors.md#exceptions)에 정리해 두었습니다. 기기 ID가 없거나
맞지 않는 상태의 로그인 호출은
`AuthError(1028, "PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)")`로 실패합니다.

## 비동기 전체 예제

```python
import asyncio

from silverpalace import AsyncPassport


async def main() -> None:
    async with AsyncPassport(
        passport_login="YOUR_PASSPORT_LOGIN",
        device_id="YOUR_HE_PASSPORT_DEVICE_ID",
    ) as client:
        roles = await client.get_roles()
        if not roles:
            print("이 계정에 캐릭터가 없습니다")
            return
        role = roles[0]
        result = await client.redeem_code("YOUR_REDEEM_CODE", role=role)
        print(result.ok, result.code, result.message)
        history = await client.get_gift_history(role=role, page=1)
        print(history.total, history.page, history.limit, len(history.records))


asyncio.run(main())
```
