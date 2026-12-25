# 캐릭터 목록 보기

`get_roles()`는 내 Elementa 계정에 연결된 게임 캐릭터(역할) 목록을 가져옵니다. 각
캐릭터는 이름, UID, 서버 정보를 담은 [`Role`](../models-and-errors.md#role)
객체입니다.

## 기본 코드

```python
from silverpalace import Passport

client = Passport(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

roles = client.get_roles()
for role in roles:
    print(role.role_name, role.role_uid, role.server_id, role.server_name)
```

`print(roles)`로 전체 목록을 출력하면 다음과 같습니다.

**출력 예시**

```text
[Role(role_uid='1000000001', server_id='1000000001', role_name='Detective', server_name='Example Server', app_id='silver', app_name='Silver Palace', channel_name='official', server_type='normal', binding_type='passport', role_status=1, bind_at=1700000000000, updated_at=1700000000000)]
```

`passportLogin` 쿠키로 인증하고(클라이언트에는 짝이 되는 `device_id=`도 함께 넘기세요 —
[인증](../authentication.md) 참고), 결과는 캐시하지 않습니다 — 다시 부르면 서비스에
다시 요청합니다. `Role`은 Pydantic 모델이라 다른 모델처럼 `role.model_dump()`,
`role.model_dump_json()`을 쓸 수 있습니다.

계정을 만들었지만 아직 게임을 실행하지 않은 경우 캐릭터가 없습니다. 서비스가 빈
응답을 돌려주면 `get_roles()`는 빈 리스트 `[]`를 반환합니다. 이 상태에서
`redeem_code()`와 `get_gift_history()`는
`RoleQueryError(None, "No roles found for this account. Launch the game and create a character first.")`를
냅니다.

## 필터링하려면

`role_query_scope`의 기본값은 `"ALL"`입니다. 추가로 넘긴 키워드 인자는 검증 없이
그대로 쿼리에 들어갑니다.

```python
roles = client.get_roles(role_query_scope="ALL")
roles = client.get_roles(role_query_scope="ALL", some_filter="value")
```

필터 이름과 값은 silver.py가 따로 확인하지 않으니, 넘긴 형태 그대로 전달됩니다.
이 방식은 Python 식별자로 쓸 수 있는 키워드 인자만 넘길 수 있습니다.

## 바로 리딤에 넘기려면

캐릭터 정보는 보통 다른 호출에 넘기려고 쓸 때가 많습니다. `Role` 객체를 그대로
`role=`로 넘기는 것이 권장 방식입니다 — `redeem_code()`와 `get_gift_history()`가
`role_uid`와 `server_id`를 함께 읽습니다:

```python
role = client.get_roles()[0]
result = client.redeem_code("YOUR-REDEEM-CODE", role=role)
```

`role_id=role.role_uid, world_id=role.server_id`를 직접 넘기는 방식도 그대로 됩니다.
캐릭터를 지정하지 않으면 두 호출 모두 `get_roles()`의 첫 번째 캐릭터를 알아서
고릅니다.

## 비동기로 쓰려면

```python
import asyncio

from silverpalace import AsyncPassport


async def main() -> None:
    async with AsyncPassport.from_cookie_file("cookies.json") as client:
        roles = await client.get_roles()
        for role in roles:
            print(role.role_name, role.role_uid, role.server_id)


asyncio.run(main())
```

## 에러 잡기

서비스가 오류 코드를 돌려주면
[`RoleQueryError`](../models-and-errors.md#rolequeryerror)가 납니다.

```python
from silverpalace import RoleQueryError, Passport

client = Passport(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

try:
    roles = client.get_roles()
except RoleQueryError as exc:
    print("캐릭터 조회 실패:", exc.code, exc.message)   # 예: 1028 PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)
```

짝이 되는 `he_passport_device_id`를 `device_id=`로 넘기지 않으면
`AuthError`가 `code: 1028`(`PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)`)으로 납니다 —
[인증](../authentication.md#device-id-udid)을 참고하세요.

## 다음 문서

- [리딤 코드 입력하기](redeem-code.md) — 캐릭터의 `role_uid`와 `server_id`를 씁니다.
- [토큰 가져오기](fetch-current-token.md) — 캐릭터 조회에 쓰는 세션을 확인합니다.
