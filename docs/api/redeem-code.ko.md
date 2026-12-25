# 리딤 코드 입력하기

`redeem_code()`는 게임 캐릭터 중 하나에 리딤 코드를 입력합니다. 캐릭터를 따로
지정하지 않으면 계정의 첫 번째 캐릭터에 적용됩니다.

## 기본 코드

```python
from silverpalace import Passport

client = Passport(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

result = client.redeem_code("YOUR-REDEEM-CODE")
print(result.ok, result.code, result.message)
```

`print(result)`로 전체 `ExchangeResult`를 출력하면 다음과 같습니다. 성공했다면:

**출력 예시 (성공)**

```text
ExchangeResult(ok=True, code=0, message='Success')
```

실패했다면:

**출력 예시 (실패)**

```text
ExchangeResult(ok=False, code=1001, message='Invalid redeem code')
```

코드 앞뒤의 공백은 알아서 떼어 냅니다. `fetch_current_token()`을 아직 부르지
않았어도 토큰을 자동으로 가져옵니다.

## 성공/실패 확인하기

돌려받는 것은 `ok`, `code`, `message`와 서버 응답을 그대로 담은 `raw`를 가진
[`ExchangeResult`](../models-and-errors.md#exchangeresult)입니다. 기본 설정에서는
입력에 실패해도 예외가 나지 않으니 `result.ok`를 확인하세요. `ExchangeResult`는
Pydantic 모델이라 `result.model_dump()`, `result.model_dump_json()`도 쓸 수 있습니다.

```python
result = client.redeem_code("  YOUR-REDEEM-CODE  ")
if result.ok:
    print("입력 완료:", result.message)
else:
    print(f"실패 ({result.code}): {result.message}")
```

## 예외로 처리하려면

실패할 때 예외를 받고 싶다면 `raise_for_code=True`를 넘기세요.

```python
from silverpalace import ExchangeError, Passport

client = Passport(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

try:
    result = client.redeem_code("YOUR-REDEEM-CODE", raise_for_code=True)
    print("입력 완료:", result.code)
except ExchangeError as exc:
    print("실패:", exc.code, exc.message, exc.raw)
```

## 다른 캐릭터에 넣으려면

이미 [`Role`](../models-and-errors.md#role) 객체가 있다면 `role=`로 넘기는 것이
권장 방식입니다 — 캐릭터의 `role_uid`와 `server_id`를 한 번에 씁니다:

```python
roles = client.get_roles()
result = client.redeem_code("YOUR-REDEEM-CODE", role=roles[0])
```

원한다면 `role_id`와 `world_id`를 직접 넘겨도 됩니다:

```python
roles = client.get_roles()
role = roles[0]
result = client.redeem_code(
    "YOUR-REDEEM-CODE", role_id=role.role_uid, world_id=role.server_id,
)
```

ID를 직접 적어도 됩니다: `client.redeem_code("YOUR-REDEEM-CODE", role_id="ROLE_UID", world_id="SERVER_ID")`.

명시적인 `role_id`나 `world_id`가 있으면 `role=`의 해당 값보다 우선합니다. 어느
쪽에도 값이 없으면 `get_roles()`의 첫 번째 캐릭터가 쓰입니다 — `role=`을 넘기면
`get_roles()`를 따로 부르지 않습니다. 계정에 캐릭터가 하나도 없으면
[`RoleQueryError`](../models-and-errors.md#rolequeryerror)가 납니다.

## 여러 코드를 한 번에 넣으려면

코드마다 한 번씩 부르면 됩니다. 이벤트 코드 목록이 있을 때 쓸 수 있는 형태입니다.

```python
codes = ["CODE-ONE", "CODE-TWO", "CODE-THREE"]

for code in codes:
    result = client.redeem_code(code)
    print(code, result.ok, result.message)
```

`message`보다 자세한 내용이 필요하면 `result.raw`에 전체 응답이 들어 있습니다.

## 언어를 바꾸려면

`lang=`으로 리딤 서비스에 보내는 언어를 정할 수 있습니다. 기본값은 `client.lang`
(`"en"`)입니다. `utm_source`, `utm_medium`, `utm_campaign`도 받으며 기본값은 빈
문자열입니다. 예를 들어 `lang="ko"`로 한국어를 지정합니다.

```python
result = client.redeem_code("YOUR-REDEEM-CODE", lang="ko")
```

## 비동기로 쓰려면

```python
import asyncio

from silverpalace import AsyncPassport


async def main() -> None:
    async with AsyncPassport.from_cookie_file("cookies.json") as client:
        result = await client.redeem_code("YOUR-REDEEM-CODE")
        print(result.ok, result.code, result.message)


asyncio.run(main())
```

## 에러 잡기

```python
from silverpalace import AuthError, ExchangeError, RoleQueryError, Passport

client = Passport(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

try:
    result = client.redeem_code("YOUR-REDEEM-CODE", raise_for_code=True)
except RoleQueryError as exc:
    print("이 계정에 캐릭터가 없습니다:", exc.message)
except ExchangeError as exc:
    print("코드가 거부되었습니다:", exc.code, exc.message)
except AuthError as exc:
    print("쿠키가 유효하지 않습니다:", exc.code, exc.message)   # 1028 = PASSPORT_DEVICE_NOT_TRUSTED_ERROR
```

`code: 1028`(`PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)`)인 `AuthError`는 짝이 되는
브라우저 `he_passport_device_id`를 `device_id=`로 넘기지 않았거나(다른 UUID를 넘긴
경우) 토큰 요청이 거부되었다는 뜻입니다. `exc.code`가 `None`인 `RoleQueryError`는
아직 캐릭터가 없다는 뜻이나, 게임을 먼저 실행하세요.

2xx가 아닌 HTTP 응답은 `requests.HTTPError`(비동기 클라이언트는
`httpx.HTTPStatusError`)로 올라옵니다. 전체 목록은
[모델 및 오류](../models-and-errors.md#exceptions)에 있습니다.

## 다음 문서

- [리딤 내역 보기](get-gift-history.md) — 지금까지 입력한 내역을 확인합니다.
- [캐릭터 목록 보기](get-roles.md) — `role_uid`와 `server_id` 값을 찾습니다.
