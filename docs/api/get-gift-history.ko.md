# 리딤 내역 보기

`get_gift_history()`는 지금까지 입력한 리딤 코드 내역을 페이지 단위로 보여 줍니다.
각 항목은 코드와 사용 시각을 담은 [`GiftRecord`](../models-and-errors.md#giftrecord)
객체입니다.

## 기본 코드

```python
from silverpalace import Passport

client = Passport(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

page = client.get_gift_history()
print(f"페이지 {page.page} / 전체 {page.total} / 페이지당 {page.limit}")
for record in page.records:
    print(record.id, record.code, record.created_at)
```

`print(page)`로 전체 객체를 출력하면 다음과 같습니다.

**출력 예시**

```text
GiftHistoryPage(records=[GiftRecord(id=123, code='SAMPLECODE', role_id='1000000001', world_id='1000000001', created_at='2026-01-01 12:00:00')], total=1, page=1, limit=10)
```

결과는 `records`, `total`, `page`, `limit`을 가진
[`GiftHistoryPage`](../models-and-errors.md#gifthistorypage)입니다. 인자 없이
부르면 계정의 첫 번째 캐릭터와 첫 페이지를 사용합니다. 두 모델 모두 Pydantic
모델이라 `page.model_dump()`, `page.model_dump_json()`을 쓸 수 있습니다(항목 포함).

## 다른 캐릭터/서버를 보려면

이미 [`Role`](../models-and-errors.md#role) 객체가 있다면 `role=`로 넘기는 것이
권장 방식입니다:

```python
roles = client.get_roles()
role = roles[0]
page = client.get_gift_history(role=role)
```

원한다면 `role_id`와 `world_id`를 직접 넘겨도 됩니다:

```python
page = client.get_gift_history(
    role_id=role.role_uid, world_id=role.server_id,
)
```

명시적인 `role_id`나 `world_id`가 있으면 `role=`의 해당 값보다 우선합니다.
`role_id`(또는 `role=`)를 직접 넘기면 캐릭터 목록을 따로 조회하지 않으며,
`role=`을 쓰면 `get_roles()` 호출도 아낄 수 있습니다. `world_id`는 직접 넘기거나
`role=`이 값을 채운 경우에만 함께 보냅니다.

## 전체 내역을 하나씩 받기

`iter_gift_history()`는 페이지를 알아서 넘기며
[`GiftRecord`](../models-and-errors.md#giftrecord)를 하나씩 돌려줍니다. 1페이지부터
시작해 `limit`개를 다 돌려주거나 서비스에 더 받을 내역이 없을 때 멈춥니다:

```python
roles = client.get_roles()
role = roles[0]

for record in client.iter_gift_history(role=role, limit=25):
    print(record.id, record.code, record.created_at)
```

루프 대신 리스트로 받고 싶다면 `list(client.iter_gift_history(role=role, limit=25))`로
같은 항목들을 모을 수 있습니다. `limit=0`이면 요청을 보내지 않습니다. 비동기
클라이언트에서는 `async for`를 씁니다:

```python
async for record in client.iter_gift_history(role=role, limit=25):
    print(record.id, record.code, record.created_at)

recent = [r async for r in client.iter_gift_history(role=role, limit=25)]
```

`limit`을 생략하면 전체 내역을 받습니다. 페이지를 직접 제어하고 싶을 때는 아래
`page=` 수동 루프를 그대로 쓰면 됩니다.

## 다음 페이지를 보려면

`page`는 `1`부터 시작합니다. 페이지 번호로 다음 페이지를 요청하세요.

```python
page = client.get_gift_history(role=role, page=2)
print(len(page.records))
```

전체 개수에 도달할 때까지 모든 페이지를 돌 수도 있습니다.

```python
page_number = 1
while True:
    page = client.get_gift_history(role=role, page=page_number)
    for record in page.records:
        print(record.id, record.code, record.created_at)
    if page_number * page.limit >= page.total:
        break
    page_number += 1
```

## 언어를 바꾸려면

`lang=`으로 리딤 서비스에 보내는 언어를 정합니다. 기본값은 `client.lang`
(`"en"`)입니다. 예를 들어 `lang="ko"`로 한국어를 지정합니다.

```python
page = client.get_gift_history(lang="ko")
```

## 비동기로 쓰려면

```python
import asyncio

from silverpalace import AsyncPassport


async def main() -> None:
    async with AsyncPassport.from_cookie_file("cookies.json") as client:
        page = await client.get_gift_history()
        for record in page.records:
            print(record.id, record.code, record.created_at)


asyncio.run(main())
```

## 에러 잡기

`redeem_code()`와 달리, 이 호출은 서비스가 0이 아닌 코드를 돌려주면 항상
[`ExchangeError`](../models-and-errors.md#exchangeerror)를 냅니다.

```python
from silverpalace import AuthError, ExchangeError, RoleQueryError, Passport

client = Passport(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

try:
    page = client.get_gift_history()
except RoleQueryError as exc:
    print("이 계정에 캐릭터가 없습니다:", exc.message)
except ExchangeError as exc:
    print("리딤 내역 조회 실패:", exc.code, exc.message)
except AuthError as exc:
    print("토큰 요청 실패:", exc.code, exc.message)   # 1028 = PASSPORT_DEVICE_NOT_TRUSTED_ERROR
```

아직 캐릭터가 없으면 `exc.code`가 `None`, `exc.message`가
`"No roles found for this account. Launch the game and create a character first."`입니다.
`code: 1028`(`PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)`)인 `AuthError`는 짝이 되는
브라우저 `he_passport_device_id`를 `device_id=`로 넘기지 않았다는 뜻입니다.

## 다음 문서

- [리딤 코드 입력하기](redeem-code.md) — 새 코드를 입력합니다.
- [캐릭터 목록 보기](get-roles.md) — `role_uid`와 `server_id` 값을 찾습니다.
