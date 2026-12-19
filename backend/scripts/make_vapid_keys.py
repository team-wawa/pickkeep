"""웹 푸시용 VAPID 키 한 쌍을 만들어 출력한다. 출력값을 backend/.env 와 Render 환경변수에 붙여넣는다.

backend 폴더에서: python scripts/make_vapid_keys.py
키는 팀에서 한 번만 만들어 같이 쓴다. 키를 바꾸면 이미 구독한 브라우저는 다시 구독해야 한다.
"""

import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def main() -> None:
    key = ec.generate_private_key(ec.SECP256R1())
    private = key.private_numbers().private_value.to_bytes(32, "big")
    public = key.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )
    print(f"VAPID_PUBLIC_KEY={b64url(public)}")
    print(f"VAPID_PRIVATE_KEY={b64url(private)}")


if __name__ == "__main__":
    main()
