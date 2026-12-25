# 인증

silver.py는 아이디와 비밀번호로 로그인하지 않습니다. 대신 **이미 Elementa / Silver
Palace 웹사이트에 로그인한 브라우저 세션의 쿠키**를 그대로 사용합니다 — 공식
사이트가 쓰는 것과 같은 쿠키입니다. 한 번 클라이언트에 넘겨 두면 서버가 쿠키를
갱신할 때 라이브러리가 알아서 최신 값으로 유지해 줍니다.

## 필요한 쿠키

| 쿠키 | 필수 여부 | 용도 |
| --- | --- | --- |
| `passportLogin` | 필수 | 로그인된 세션. 모든 계정 호출에 사용합니다. |
| `he_passport_device_id` | 권장 | 기기 식별자. `client.udid`에도 저장됩니다. |
| `silver_website_session` | 선택 | Silver Palace 사이트용 세션 쿠키. |

값은 브라우저에서 Elementa / Silver Palace 웹사이트에 로그인한 뒤
`elementagames.com`에 설정된 쿠키를 읽거나(또는 쿠키 파일로 내보내) 얻을 수
있습니다. `passportLogin`이 있으면 누구든 계정을 조작할 수 있으니 비밀번호처럼
다뤄 주세요.

## 클라이언트에 쿠키 넘기기

=== "키워드 인자로"

    ```python
    from silverpalace import SilverClient

    client = SilverClient(
        passport_login="YOUR_PASSPORT_LOGIN",
        device_id="YOUR_HE_PASSPORT_DEVICE_ID",
        silver_website_session="OPTIONAL_WEBSITE_SESSION",
    )
    ```

=== "딕셔너리로"

    ```python
    from silverpalace import SilverClient

    client = SilverClient(
        cookies={
            "passportLogin": "YOUR_PASSPORT_LOGIN",
            "he_passport_device_id": "YOUR_DEVICE_ID",
            "silver_website_session": "OPTIONAL_WEBSITE_SESSION",
        }
    )
    ```

=== "쿠키 파일로"

    ```python
    from silverpalace import SilverClient

    # 파일이 있으면 읽어 들이고, 갱신된 쿠키도 이 파일에 다시 저장합니다.
    client = SilverClient(cookie_file="cookies.json")

    # 같은 뜻의 편의 생성자:
    client = SilverClient.from_cookie_file("cookies.json")
    ```

=== "실행 중에"

    ```python
    client.set_cookies(
        passport_login="YOUR_PASSPORT_LOGIN",
        device_id="YOUR_HE_PASSPORT_DEVICE_ID",
    )
    client.save_cookies("cookies.json")
    ```

몇 가지 알아 둘 점:

- `cookies` 딕셔너리에서 값이 빈 항목은 건너뜁니다.
- `device_id=`는 `client.udid`를 설정합니다. `cookies`에 넣은
  `he_passport_device_id`는 `client.udid`가 아직 비어 있을 때만 사용됩니다.
- 이미 있는 `cookie_file`은 키워드 인자를 적용하기 전에 먼저 읽어 들입니다. 그래서
  직접 넘긴 값이 우선합니다.

## 쿠키 파일 형식

`save_cookies()`는 쿠키 하나마다 객체 하나를 담은 JSON 배열을 씁니다.

```json
[
  {
    "name": "passportLogin",
    "value": "YOUR_PASSPORT_LOGIN",
    "domain": ".elementagames.com",
    "path": "/",
    "expires": 1767225600,
    "secure": false
  },
  {
    "name": "he_passport_device_id",
    "value": "YOUR_HE_PASSPORT_DEVICE_ID",
    "domain": ".elementagames.com",
    "path": "/",
    "expires": null,
    "secure": false
  }
]
```

`load_cookies()`는 `{"name": "value"}` 형태의 평범한 객체도 받습니다. 배열 항목에
`domain`이나 `path`가 없으면 `.elementagames.com`과 `/`를 사용합니다.

`cookies.json`은 저장소의 `.gitignore`에 들어 있습니다 — 버전 관리에 올리지
마세요.

## 쿠키 최신 상태 유지하기

- 서버가 `passportLogin`을 갱신하면 세션이 새 값을 자동으로 받아들입니다.
- `cookie_file`을 지정하고 `auto_save_cookies=True`(기본값)이면, 요청이 있을 때마다
  그리고 클라이언트를 닫을 때 갱신된 쿠키를 파일에 다시 저장합니다.
- 자동 저장을 끄려면 `auto_save_cookies=False`를 넘기거나 `cookie_file`을 비워
  두세요.

```python
from silverpalace import SilverClient

with SilverClient(cookie_file="cookies.json") as client:
    roles = client.get_roles()
# cookies.json에 갱신된 만료 시각을 포함한 최신 쿠키가 저장됩니다
```

경로도 `cookie_file`도 없이 `save_cookies()`를 부르면 `ValueError`가 납니다.

## 로그인 쿠키 갱신 {: #refreshing-the-login-cookie }

`passportLogin`은 만료 시각이 요청할 때마다 늘어나는 슬라이딩 방식이라, 요청을
보낼 때마다 로그인 세션이 연장됩니다. 오래 켜 두는 봇이나 스크립트에서는
`update_passport()`로 세션을 따로 연장할 수 있습니다.

```python
from silverpalace import SilverClient

client = SilverClient(cookie_file="cookies.json")

new_passport = client.update_passport()
print(new_passport)   # 갱신된 passportLogin 값
```

`update_passport()`는 갱신된 `passportLogin` 값을 `str`로 돌려주며, 세션에 그런
쿠키가 없으면 `None`을 돌려줍니다. 호출하면 `client.token`도 새로 받아지고
`client.passport_login`에도 새 값이 반영되며, `auto_save_cookies=True`이면 새 쿠키가
`cookie_file`에 다시 저장됩니다. 비동기 클라이언트에서는 `new_passport = await
client.update_passport()`로 부릅니다.

## 기기 ID(`udid`)

`fetch_current_token()`은 기기 ID를 함께 보냅니다. 클라이언트는 아래 순서로
고릅니다.

1. `fetch_current_token()`의 `udid=` 인자
2. `client.udid` (`device_id=`나 `he_passport_device_id` 쿠키로 설정)
3. `he_passport_device_id` 쿠키
4. 새로 만든 랜덤 UUID — 해당 호출에만 쓰고 저장하지 않습니다.

## 어떤 호출에 어떤 자격 증명을 쓰나요

| 호출 | 사용하는 것 |
| --- | --- |
| [`fetch_current_token`](api/fetch-current-token.md) | `passportLogin` 쿠키 |
| [`update_passport`](#refreshing-the-login-cookie) | `passportLogin` 쿠키 |
| [`get_roles`](api/get-roles.md) | `passportLogin` 쿠키 |
| [`redeem_code`](api/redeem-code.md) | `client.token`의 게임 토큰 — 없으면 자동으로 가져옵니다 |
| [`get_gift_history`](api/get-gift-history.md) | `client.token`의 게임 토큰 — 없으면 자동으로 가져옵니다 |

캐시된 토큰은 `client.token`([`TokenInfo`](models-and-errors.md#tokeninfo))에
있습니다. `redeem_code()`와 `get_gift_history()`는 `client.token`이 비어 있으면 알아서
`fetch_current_token()`을 부르고, 새 토큰이 필요할 때는 직접 호출하면 됩니다.

## 다음 문서

- [클라이언트](client.md) — 모든 생성자 옵션과 클라이언트 닫는 법
- [토큰 가져오기](api/fetch-current-token.md) — 게임 세션 토큰 받기
