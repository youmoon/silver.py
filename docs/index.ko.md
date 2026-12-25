# silver.py

**Silver Palace**(Elementa Games) 웹 엔드포인트용 비공식 Python API 래퍼입니다.

!!! warning "비공식 프로젝트"
    silver.py는 커뮤니티에서 만든 라이브러리이며 Elementa Games와 제휴하거나 보증을
    받은 프로젝트가 아닙니다. 사용에 따른 책임은 사용자 본인에게 있으며, 게임의 서비스
    이용 약관을 지켜 사용해 주세요.

## 주요 기능

- **동기·비동기 클라이언트** — `SilverClient`(`requests` 기반)와
  `SilverAsyncClient`(`httpx` 기반)가 같은 메서드를 제공합니다.
- **쿠키로 로그인** — 이미 로그인한 Elementa 웹 세션의 쿠키를 그대로 사용합니다. 서버가
  갱신한 쿠키는 세션에 계속 반영되고, `cookie_file`을 지정하면 자동으로 파일에도
  저장됩니다.
- **캐릭터와 리딤 코드** — 계정에 연결된 캐릭터를 확인하고, 리딤 코드를 입력하고, 선물
  내역을 페이지별로 조회할 수 있습니다.
- **Pydantic 모델과 간단한 예외 계층** — 모든 응답이 Pydantic v2 `BaseModel`
  (`model_dump()`, `model_dump_json()`)이고, 모든 예외가 `SilverPalaceError` 아래에
  있습니다.

## 요구 사항

- Python 3.10 이상(`requires-python = ">=3.10"`). 저장소는 `.python-version`에서 3.12를
  사용합니다.
- 실행 의존성: `requests>=2.31.0`, `httpx>=0.27.0`, `cryptography>=42.0.0`,
  `pydantic>=2.7.0`.

## 설치

이 프로젝트는 [uv](https://docs.astral.sh/uv/)로 관리합니다.

```bash
git clone https://github.com/youmoon/silver.py.git
cd silver.py
uv sync
```

문서 도구(MkDocs Material)는 선택 사항인 `docs` 의존성 그룹에 들어 있습니다.

```bash
uv sync --group docs
```

## 빠른 시작

```python
from silverpalace import SilverClient

client = SilverClient(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

print(client.get_roles())
print(client.redeem_code("YOUR_GIFT_CODE"))
```

두 쿠키는 모두 필수이며 같은 브라우저 세션에서 가져와야 합니다. `passportLogin`
쿠키와 그와 짝을 이루는 `he_passport_device_id`(`device_id=`)입니다. 짝이 되는 기기
ID를 넘기지 않으면 토큰 요청이
`AuthError(1028, "PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)")`로 실패합니다.

쿠키 파일을 함께 쓰면 실행 사이에 갱신된 쿠키가 유지됩니다.

```python
from silverpalace import SilverClient

with SilverClient.from_cookie_file("cookies.json") as client:
    for role in client.get_roles():
        print(role.role_name, role.role_uid, role.server_id)
```

비동기는 `await`만 붙이면 똑같습니다.

```python
import asyncio

from silverpalace import SilverAsyncClient


async def main() -> None:
    async with SilverAsyncClient.from_cookie_file("cookies.json") as client:
        roles = await client.get_roles()
        print(roles)


asyncio.run(main())
```

## 가져올 수 있는 것들

| 임포트 | 내용 |
| --- | --- |
| `from silverpalace import SilverClient, SilverAsyncClient` | 동기·비동기 클라이언트 |
| `from silverpalace import APIEnvelope, TokenInfo, Role, GiftRecord, GiftHistoryPage, ExchangeResult` | 응답 모델 (Pydantic v2) |
| `from silverpalace import SilverPalaceError, APIError, AuthError, RoleQueryError, ExchangeError, CryptoError` | 예외 |

프로젝트 이름은 `silver.py`이고 패키지 이름은 `silverpalace`입니다.

```python
from silverpalace import SilverClient  # 패키지 임포트 이름
```

## 문서

- [인증](authentication.md) — 필요한 쿠키가 무엇인지, 클라이언트에 어떻게 넘기는지
  설명합니다.
- [클라이언트](client.md) — 두 클라이언트의 생성자 옵션, 생명주기, 쿠키 도우미를
  다룹니다.
- 가이드:
    - [토큰 가져오기](api/fetch-current-token.md) — 쿠키로 게임 세션 토큰을 받아
      옵니다.
    - [캐릭터 목록 보기](api/get-roles.md) — 계정에 연결된 게임 캐릭터를 확인합니다.
    - [리딤 코드 입력하기](api/redeem-code.md) — 리딤 코드를 입력합니다.
    - [선물 내역 보기](api/get-gift-history.md) — 받은 선물 내역을 페이지별로
      조회합니다.
- [모델 및 오류](models-and-errors.md) — 모든 모델 필드와 예외 계층을 정리했습니다.
