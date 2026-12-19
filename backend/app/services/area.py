"""동네 이름 비교 (#124). AI·사람이 같은 동네를 "성수", "성수동", "성수역"처럼 다르게 적어도 같은 동네로 본다.

프론트 frontend/src/utils/area.js 의 areaKey() 와 같은 규칙이다. 한쪽을 바꾸면 같이 바꾼다.
"""

# 끝에서 떼어 낼 글자. 떼고 남은 이름이 2글자 이상일 때만 뗀다 ("명동", "역삼"은 그대로)
SUFFIXES = ("역", "동")


def area_key(name: str | None) -> str | None:
    """비교용 동네 이름. 공백을 없애고 끝의 '역'·'동'을 뗀다. 비어 있으면 None.

    예) "성수동" → "성수", "성수역" → "성수", " 성수 " → "성수", "명동" → "명동"
    """
    if not name:
        return None
    key = "".join(name.split())
    for suffix in SUFFIXES:
        if key.endswith(suffix) and len(key) - len(suffix) >= 2:
            key = key[: -len(suffix)]
    return key or None
