# 모델 및 오류

응답은 [Pydantic v2](https://docs.pydantic.dev/) `BaseModel` 객체로 돌아옵니다. 필드는
snake_case로 쓰고, 각 필드는 Pydantic alias로 서비스의 camelCase 키와 연결됩니다
(`channel_token` ↔ `channelToken`). 두 표기를 모두 받아들이고
(`populate_by_name=True`), 서비스가 보낸 알 수 없는 키도 그대로 보관하며
(`extra="allow"`), 모든 모델에는 래퍼가 노출하지 않는 원본 딕셔너리가 `raw`
필드에 있습니다. `raw`는 `repr()`과 `model_dump()`에서 제외됩니다.

평범한 Pydantic 모델이므로 `model_dump()`, `model_dump_json()`, `model_validate()`를
그대로 쓸 수 있습니다.

```python
role = client.get_roles()[0]
role.model_dump()["role_name"]          # 'Detective'
role.model_dump_json()                  # raw를 제외한 JSON 문자열
Role.model_validate({"roleUid": "1000000001", "serverId": "1000000001"})
```

## 공개 임포트

`from silverpalace import ...`로 가져올 수 있는 것:

- 클라이언트: `SilverClient`, `SilverAsyncClient`
- 모델: `APIEnvelope`, `TokenInfo`, `Role`, `GiftRecord`, `GiftHistoryPage`, `ExchangeResult`
- 오류: `SilverPalaceError`, `CryptoError`, `APIError`, `AuthError`, `RoleQueryError`, `ExchangeError`

## 모델

### APIEnvelope {: #apienvelope }

암호화된 로그인 API 응답을 감싸는 평문 JSON 엔벨로프입니다.

| 필드 | 타입 | 기본값 | 설명 |
| --- | --- | --- | --- |
| `code` | `int` | *(필수)* | 성공이면 `0`, 신뢰되지 않은 기기면 `1028` 등 |
| `message` | `str` | `""` | 서비스 메시지 (예: `PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)`) |
| `data` | `Any` | `None` | 성공이면 silver.py가 복호화하는 Base64 AES-GCM 암호문, 실패하면 `null` |

`code`가 0이 아니면(`1028` 등) 복호화를 시도하지 않고 그대로 돌려보내 맞는 예외
(`AuthError` / `RoleQueryError`)가 납니다.

### TokenInfo {: #tokeninfo }

[`fetch_current_token`](api/fetch-current-token.md)이 돌려주는 세션 토큰 정보입니다.

| 필드 | 타입 | 기본값 | 설명 |
| --- | --- | --- | --- |
| `channel_token` | `str` | *(필수)* | `channelToken` (문자열로 변환, 없으면 `""`) |
| `hei_token` | `str` | *(필수)* | `heiToken` (문자열로 변환, 없으면 `""`) |
| `passport_id` | `str \| int \| None` | `None` | `passportId` |
| `server_id` | `str \| None` | `None` | `serverId`, 있으면 문자열로 변환 |
| `unionid` | `str \| None` | `None` | `unionid` |
| `channel_uid` | `str \| None` | `None` | `channelUid` |
| `channel_name` | `str` | `"official"` | `channelName`, 비었거나 없으면 `"official"` |
| `login_status` | `str \| None` | `None` | `loginStatus` |
| `expire_time` | `int \| None` | `None` | `expireTime` |
| `raw` | `dict[str, Any]` | `{}` (`repr=False`, `model_dump()`에서 제외) | 응답 원본 딕셔너리 |

### Role {: #role }

[`get_roles`](api/get-roles.md)가 돌려주는 게임 캐릭터(역할) 정보입니다.

| 필드 | 타입 | 기본값 | 설명 |
| --- | --- | --- | --- |
| `role_uid` | `str` | *(필수)* | `roleUid` (문자열로 변환, 없으면 `""`) |
| `server_id` | `str` | *(필수)* | `serverId` (문자열로 변환, 없으면 `""`) |
| `role_name` | `str` | `""` | `roleName` |
| `server_name` | `str` | `""` | `serverName` |
| `app_id` | `str` | `"silver"` | `appId` (없으면 `"silver"`) |
| `app_name` | `str` | `""` | `appName` |
| `channel_name` | `str` | `"official"` | `channelName`, 비었거나 없으면 `"official"` |
| `server_type` | `str` | `""` | `serverType` |
| `binding_type` | `str` | `""` | `bindingType` |
| `role_status` | `int \| None` | `None` | `roleStatus` |
| `bind_at` | `int \| None` | `None` | `bindAt` |
| `updated_at` | `int \| None` | `None` | `updatedAt` |
| `raw` | `dict[str, Any]` | `{}` (`repr=False`, `model_dump()`에서 제외) | 캐릭터 원본 딕셔너리 |

### GiftRecord {: #giftrecord }

[`get_gift_history`](api/get-gift-history.md)가 돌려주는 입력 완료된 선물 하나입니다.

| 필드 | 타입 | 기본값 | 설명 |
| --- | --- | --- | --- |
| `id` | `int` | *(필수)* | `id`, `int(...)`로 변환 (없으면 `0`) |
| `code` | `str` | *(필수)* | `code` |
| `role_id` | `str` | *(필수)* | `roleId` |
| `world_id` | `str` | *(필수)* | `worldId` |
| `created_at` | `str` | *(필수)* | `createdAt` |
| `raw` | `dict[str, Any]` | `{}` (`repr=False`, `model_dump()`에서 제외) | 항목 원본 딕셔너리 |

### GiftHistoryPage {: #gifthistorypage }

[`get_gift_history`](api/get-gift-history.md)가 돌려주는 페이지 단위 결과입니다.

| 필드 | 타입 | 기본값 | 설명 |
| --- | --- | --- | --- |
| `records` | `list[GiftRecord]` | *(필수)* | 항목마다 하나씩 만든 `GiftRecord` 목록 |
| `total` | `int` | *(필수)* | 전체 개수, 없으면 `len(records)` |
| `page` | `int` | *(필수)* | 현재 페이지, 없으면 요청한 `page` 값 |
| `limit` | `int` | `10` | 페이지당 개수, 없으면 `10` |

### ExchangeResult {: #exchangeresult }

[`redeem_code`](api/redeem-code.md)가 돌려주는 결과입니다.

| 필드 | 타입 | 기본값 | 설명 |
| --- | --- | --- | --- |
| `ok` | `bool` | *(필수)* | 응답 `code`가 `0`이면 `True` |
| `code` | `int` | *(필수)* | 응답 코드를 `int`로 변환 (없으면 `-1`) |
| `message` | `str` | *(필수)* | 응답의 `desc` 문구 |
| `raw` | `dict[str, Any]` | `{}` (`repr=False`, `model_dump()`에서 제외) | 디코딩한 전체 응답 |

`redeem_code`는 `raise_for_code=True`가 아닌 한 실패할 때도 이 객체를 돌려줍니다.

## 예외 {: #exceptions }

```
SilverPalaceError (Exception)
├── CryptoError
└── APIError
    ├── AuthError
    ├── RoleQueryError
    └── ExchangeError
```

### SilverPalaceError {: #silverpalaceerror }

모든 래퍼 오류의 부모 클래스입니다. 이 클래스 하나로 디코딩 실패와 API 오류를 모두
잡을 수 있습니다. `silverpalace.errors`와 패키지 루트에서 가져올 수 있습니다.

### CryptoError {: #cryptoerror }

서비스 응답을 디코딩하지 못했을 때 납니다. 따로 처리할 일은 보통 없으며,
`SilverPalaceError`로 잡으면 함께 처리됩니다.

### APIError {: #apierror }

```python
class APIError(SilverPalaceError):
    def __init__(self, code: int | str | None, message: str = "", raw: Any = None) -> None
```

| 속성 | 타입 | 설명 |
| --- | --- | --- |
| `code` | `int \| str \| None` | API 오류 코드 (코드가 없을 때는 `None`, 예: 캐릭터 없음) |
| `message` | `str` | 서비스가 준 오류 문구 또는 기본 문구 |
| `raw` | `Any` | 사용 가능한 경우 응답 원본 딕셔너리 |

문자열 표현은 `code`가 `None`이 아니면 `f"[{code}] {message}"`, 아니면 `message`이며,
둘 다 비어 있으면 `"Unknown API error"`가 됩니다.

### AuthError {: #autherror }

`fetch_current_token()`이 서비스에서 요청을 거부당했을 때 내는 `APIError`의
하위 클래스입니다. 기본 문구는 `"fetchCurrentToken failed"`입니다.

서비스는 신뢰되지 않은 기기에 `code: 1028`, 
`PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)` 엔벨로프를 돌려줍니다. silver.py는 이
엔벨로프를 복호화하지 않고 그대로 돌려보내
`AuthError(1028, "PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)")`를 냅니다. 이 오류는
`device_id`가 없거나, `passportLogin`이 발급된 브라우저의
`he_passport_device_id`와 다른 UUID일 때 납니다 — 짝이 되는 기기 ID를 넘기세요.

### RoleQueryError {: #rolequeryerror }

`get_roles()`가 서비스에서 오류를 받았을 때 내는 `APIError`의 하위 클래스입니다
(기본 문구 `"Failed to query roles"`). 계정을 만들고 게임을 실행하지 않은 경우에는
응답이 비어 오는데, 이때 `get_roles()`는 빈 리스트 `[]`를 돌려줍니다.
`redeem_code()`와 `get_gift_history()`는 자동으로 캐릭터를 골라야 하므로 이 경우
`RoleQueryError(None, "No roles found for this account. Launch the game and create a character first.")`를
냅니다.

### ExchangeError {: #exchangeerror }

선물 관련 호출이 0이 아닌 코드를 받았을 때 내는 `APIError`의 하위 클래스입니다.

- `get_gift_history()`는 0이 아닌 코드면 항상 냅니다.
- `redeem_code()`는 `raise_for_code=True`일 때만 냅니다.

`code`와 `message`는 서비스 응답에서 가져옵니다.

### 어떤 오류가 어디서 나오나요 {: #error-sources }

| 예외 | 나는 곳 |
| --- | --- |
| `CryptoError` | 응답을 디코딩하지 못한 모든 호출 |
| `AuthError` | `fetch_current_token` (요청 거부 — 예: `1028` `PASSPORT_DEVICE_NOT_TRUSTED_ERROR`) |
| `RoleQueryError` | `get_roles` (요청 거부), `redeem_code` / `get_gift_history` (캐릭터 없음) |
| `ExchangeError` | `get_gift_history` (0이 아닌 모든 코드), `redeem_code` (0이 아닌 코드 + `raise_for_code=True`) |

HTTP 단계의 실패는 감싸지 않습니다. 두 클라이언트 모두 `raise_for_status()`를
부르므로 `requests.HTTPError`(동기) 또는 `httpx.HTTPStatusError`(비동기)가 그대로
올라옵니다.

## 전체 예제

```python
from silverpalace import (
    AuthError,
    CryptoError,
    ExchangeError,
    RoleQueryError,
    SilverClient,
    SilverPalaceError,
)

client = SilverClient(passport_login="YOUR_PASSPORT_LOGIN", device_id="YOUR_DEVICE_ID")

try:
    roles = client.get_roles()
    if not roles:
        raise RoleQueryError(None, "No roles found for this account")
    result = client.redeem_code(
        "YOUR-GIFT-CODE", role_id=roles[0].role_uid, world_id=roles[0].server_id,
        raise_for_code=True,
    )
    print(result.ok, result.code, result.message)
except (AuthError, RoleQueryError, ExchangeError) as exc:
    print(f"API 오류 {exc.code}: {exc.message}", exc.raw)
except CryptoError as exc:
    print("응답을 디코딩하지 못했습니다:", exc)
except SilverPalaceError as exc:
    print("기타 래퍼 오류:", exc)
```
