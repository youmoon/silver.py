# 토큰 가져오기

`fetch_current_token()`은 `passportLogin` 쿠키를 짝이 되는 `he_passport_device_id`
(`device_id=`)와 함께 보내 게임 세션 토큰을 받아 옵니다. 보통은 직접 부를 일이 거의
없습니다 — `redeem_code()`와 `get_gift_history()`가 필요할 때 토큰을 알아서
가져옵니다. 토큰을 새로 받고 싶거나 세션 정보를 확인하고 싶을 때 직접 호출하면
됩니다.

## 기본 코드

```python
from silverpalace import SilverClient

client = SilverClient(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

token = client.fetch_current_token()
print(token.channel_name)   # 보통 "official"
print(token.server_id)
print(token.expire_time)
```

`print(token)`으로 전체 객체를 출력하면 다음과 같습니다.

**출력 예시**

```text
TokenInfo(channel_token='...', hei_token='...', passport_id='123456789', server_id='1000000001', unionid='you@example.com', channel_uid='1000000002', channel_name='official', login_status='...', expire_time=1799999999)
```

결과는 [`TokenInfo`](../models-and-errors.md#tokeninfo)이며 `client.token`에도
저장됩니다. 다시 부르면 캐시된 토큰이 새 토큰으로 바뀝니다. `TokenInfo`는 Pydantic
모델이라 `token.model_dump()`로 딕셔너리를, `token.model_dump_json()`으로 JSON
문자열을 얻을 수 있습니다(둘 다 `raw`는 빠집니다).

## 이번 호출만 기기 ID 지정하기

`udid=`를 넘기면 이번 호출에서만 다른 기기 ID를 사용합니다.

```python
token = client.fetch_current_token(udid="ANOTHER_DEVICE_ID")
```

!!! warning "`device_id`는 필수입니다"
    기기 ID는 `passportLogin`과 같은 세션의 브라우저 `he_passport_device_id`여야
    합니다. `device_id=`(또는 `he_passport_device_id` 쿠키)로 넘기지 않으면
    클라이언트가 `client.udid`와 쿠키를 거쳐 이번 호출용 랜덤 UUID를 쓰게 되고,
    서비스가 `AuthError(1028, "PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)")`로
    거부합니다. `udid=`나 `device_id=`에 다른 UUID를 넘겨도 같은 오류가 납니다.

`udid=`를 넘기지 않으면 `client.udid`(`device_id=`나 `he_passport_device_id` 쿠키로
설정), 그다음 `he_passport_device_id` 쿠키, 마지막으로 이번 호출용 랜덤 UUID 순서로
고릅니다.

선택 키워드 인자가 두 개 더 있습니다. `channel_token=`과 `hei_token=`은 값을 넘길
때만 함께 보냅니다.

## 실행 사이에 쿠키 유지하기

서버는 요청할 때마다 쿠키를 갱신합니다. 쿠키 파일을 지정해 두면 갱신된 쿠키가 호출
때마다 저장되어, 다음 실행은 최신 쿠키로 시작합니다.

```python
from silverpalace import SilverClient

with SilverClient(cookie_file="cookies.json") as client:
    token = client.fetch_current_token()
    print(token.expire_time)

# 이제 cookies.json에 갱신된 쿠키가 저장되어 있습니다

with SilverClient(cookie_file="cookies.json") as client:
    token = client.fetch_current_token()   # 최신 쿠키로 다시 요청합니다
```

## 비동기로 쓰려면

```python
import asyncio

from silverpalace import SilverAsyncClient


async def main() -> None:
    async with SilverAsyncClient.from_cookie_file("cookies.json") as client:
        token = await client.fetch_current_token()
        print(token.channel_name, token.server_id, token.expire_time)


asyncio.run(main())
```

## 에러 잡기

쿠키가 없거나 만료되었으면 [`AuthError`](../models-and-errors.md#autherror)가
납니다. 기기 ID가 없거나 신뢰되지 않으면 서비스가 `code: 1028`
(`PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)`)을 돌려주며,
`AuthError(1028, "PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)")`가 됩니다 —
`exc.code`를 확인하세요.

```python
from silverpalace import AuthError, SilverClient, SilverPalaceError

client = SilverClient(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

try:
    token = client.fetch_current_token()
except AuthError as exc:
    print("토큰 요청 실패:", exc.code, exc.message)   # 예: 1028 PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)
except SilverPalaceError as exc:
    print("예상치 못한 오류:", exc)
```

2xx가 아닌 HTTP 응답은 대신 `requests.HTTPError`(비동기 클라이언트는
`httpx.HTTPStatusError`)로 올라옵니다. 전체 목록은
[모델 및 오류](../models-and-errors.md#exceptions)에 있습니다.

## 다음 문서

- [캐릭터 목록 보기](get-roles.md) — 계정에 어떤 캐릭터가 있는지 확인합니다.
- [리딤 코드 입력하기](redeem-code.md) — 토큰으로 리딤 코드를 입력합니다.
