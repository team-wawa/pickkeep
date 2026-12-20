from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app import config
from app.auth import get_user_id
from app.services.ai import AI_RAW_KEY, analyze_image, analyze_text
from app.services.ai_errors import to_http_error
from app.services.db import save_capture

router = APIRouter()


@router.post("/analyze")
# async 가 아니라 일반 함수로 둔다. AI 호출이 오래 걸리는 동기 함수라서, async 안에서 부르면
# 그동안 서버 전체가 멈춘다 (다른 사용자의 홈 화면까지). 일반 함수는 FastAPI가 따로 돌려 준다
def analyze(
    file: Optional[UploadFile] = File(default=None),
    text: Optional[str] = Form(default=None),
    user_id: Optional[str] = Depends(get_user_id),
):
    """스크린샷 1장(file) 또는 붙여넣은 글(text)을 받아 행동 목록(JSON)을 돌려준다.

    둘 중 하나만 보낸다. 결과는 같은 형식이고, 로그인한 사용자의 캡처로 저장한다.
    """
    text = (text or "").strip()
    if file is not None and text:
        raise HTTPException(400, "이미지와 글 중 하나만 보내 주세요.")
    if file is None and not text:
        raise HTTPException(400, "분석할 이미지나 글을 보내 주세요.")

    if file is not None:
        if file.content_type not in config.ALLOWED_TYPES:
            raise HTTPException(400, f"지원하지 않는 파일 형식입니다: {file.content_type}")
        data = file.file.read()
        if len(data) > config.MAX_FILE_MB * 1024 * 1024:
            raise HTTPException(400, f"파일이 너무 큽니다. 최대 {config.MAX_FILE_MB}MB")
        original = {"image_bytes": data, "mime_type": file.content_type}
    else:
        if len(text) > config.MAX_TEXT_CHARS:
            raise HTTPException(400, f"글이 너무 깁니다. 최대 {config.MAX_TEXT_CHARS}자")
        original = {"raw_text": text}

    try:
        if file is not None:
            result = analyze_image(data, file.content_type)
        else:
            result = analyze_text(text)
    except ValueError as e:
        raise HTTPException(502, str(e))
    except Exception as e:  # AI API 오류 등. 구글 원문은 로그에만 남기고 화면에는 짧은 안내만 (#112)
        print(f"[AI 오류] {e}")
        raise to_http_error(e)

    # 후처리 전 AI 원본은 저장에만 쓰고 프론트에는 보내지 않는다
    ai_raw = result.pop(AI_RAW_KEY, None)

    # Supabase 설정이 있고 실제 AI 분석 결과일 때만 저장한다 (예시 데이터는 저장하지 않음)
    if config.USE_DB and not config.USE_MOCK:
        try:
            result["capture_id"] = save_capture(result, **original, ai_raw=ai_raw, user_id=user_id)
        except Exception as e:
            # 저장에 실패해도 분석 결과는 그대로 돌려준다
            print(f"[저장 실패] {e}")
            result.setdefault("warnings", []).append("저장 실패: 분석 결과가 저장되지 않았어요.")

    return result
