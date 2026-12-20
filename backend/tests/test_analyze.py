"""/analyze 입력(이미지·글) 처리와 저장 테스트. AI와 Supabase는 부르지 않고 가짜로 바꿔 확인한다.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from app import config
from app.main import app
from app.routers import analyze as analyze_router
from app.services import ai, db

RESULT = {"source": {"title": "공지"}, "actions": [], "warnings": []}
PNG = ("notice.png", b"fake-image", "image/png")


class AnalyzeInputTest(unittest.TestCase):
    """요청 검사와, 이미지·글이 맞는 분석 함수와 저장으로 가는지 본다."""

    def setUp(self):
        self.client = TestClient(app)
        self.calls = {}

        def fake_image(data, mime):
            self.calls["image"] = (data, mime)
            return {**RESULT, ai.AI_RAW_KEY: {"raw": True}}

        def fake_text(text):
            self.calls["text"] = text
            return {**RESULT, ai.AI_RAW_KEY: {"raw": True}}

        def fake_save(result, **kwargs):
            self.calls["save"] = kwargs
            return "capture-1"

        # 저장까지 가는 경로를 확인하려고 DB·AI를 켠 것처럼 하고, 로그인은 건너뛴다
        self.patches = [
            patch.object(analyze_router, "analyze_image", fake_image),
            patch.object(analyze_router, "analyze_text", fake_text),
            patch.object(analyze_router, "save_capture", fake_save),
            patch.object(config, "USE_DB", True),
            patch.object(config, "USE_MOCK", False),
        ]
        for p in self.patches:
            p.start()
        app.dependency_overrides[analyze_router.get_user_id] = lambda: "user-123"

    def tearDown(self):
        for p in self.patches:
            p.stop()
        app.dependency_overrides.clear()

    def post(self, **kwargs):
        return self.client.post("/analyze", **kwargs)

    def test_글을_보내면_글로_분석하고_text로_저장(self):
        res = self.post(data={"text": "  12/20 09:00 겨울 캠프  "})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.calls["text"], "12/20 09:00 겨울 캠프")  # 앞뒤 공백 제거
        self.assertNotIn("image", self.calls)
        self.assertEqual(
            self.calls["save"],
            {"raw_text": "12/20 09:00 겨울 캠프", "ai_raw": {"raw": True}, "user_id": "user-123"},
        )
        body = res.json()
        self.assertEqual(body["capture_id"], "capture-1")
        self.assertNotIn(ai.AI_RAW_KEY, body)  # AI 원본은 프론트에 안 보냄

    def test_이미지는_전처럼_이미지로_저장(self):
        res = self.post(files={"file": PNG})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.calls["image"], (b"fake-image", "image/png"))
        self.assertEqual(self.calls["save"]["image_bytes"], b"fake-image")
        self.assertEqual(self.calls["save"]["mime_type"], "image/png")
        self.assertNotIn("raw_text", self.calls["save"])

    def test_AI_사용량_초과면_429와_짧은_안내(self):
        def quota(text):
            raise RuntimeError("429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'quotaId': 'secret'}}")

        with patch.object(analyze_router, "analyze_text", quota):
            res = self.post(data={"text": "12/20 겨울 캠프"})
        self.assertEqual(res.status_code, 429)
        self.assertIn("사용량", res.json()["detail"])
        self.assertNotIn("RESOURCE_EXHAUSTED", res.text)  # 구글 원문은 화면에 안 보냄
        self.assertNotIn("save", self.calls)

    def test_AI_알_수_없는_오류는_500이고_원문을_숨긴다(self):
        def broken(data, mime):
            raise RuntimeError("내부 비밀 내용")

        with patch.object(analyze_router, "analyze_image", broken):
            res = self.post(files={"file": PNG})
        self.assertEqual(res.status_code, 500)
        self.assertNotIn("내부 비밀 내용", res.text)

    def test_둘_다_없으면_400(self):
        self.assertEqual(self.post().status_code, 400)

    def test_공백만_있는_글은_없는_것으로_400(self):
        self.assertEqual(self.post(data={"text": "   \n "}).status_code, 400)

    def test_둘_다_보내면_400(self):
        res = self.post(files={"file": PNG}, data={"text": "공지"})
        self.assertEqual(res.status_code, 400)

    def test_API_문서에서_빈_file_칸과_글을_보내도_글로_분석(self):
        res = self.post(data={"text": "공지", "file": ""})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.calls["text"], "공지")

    def test_너무_긴_글은_400(self):
        res = self.post(data={"text": "가" * (config.MAX_TEXT_CHARS + 1)})
        self.assertEqual(res.status_code, 400)
        self.assertNotIn("text", self.calls)  # AI를 부르기 전에 막는다

    def test_최대_길이까지는_통과(self):
        res = self.post(data={"text": "가" * config.MAX_TEXT_CHARS})
        self.assertEqual(res.status_code, 200)

    def test_이미지_형식_검사는_그대로(self):
        res = self.post(files={"file": ("a.pdf", b"x", "application/pdf")})
        self.assertEqual(res.status_code, 400)


class MockModeTest(unittest.TestCase):
    """키 없이 개발할 때: 글도 예시 데이터가 나오고 저장하지 않는다."""

    def test_키가_없으면_글도_예시_데이터(self):
        with patch.object(config, "USE_MOCK", True), patch.object(config, "USE_DB", False):
            res = TestClient(app).post("/analyze", data={"text": "공지"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["source"]["title"], "겨울 캠프 참가자 모집")
        self.assertNotIn("capture_id", res.json())


class AnalyzeTextTest(unittest.TestCase):
    def test_글은_이미지와_같은_분석_과정으로(self):
        with patch.object(config, "USE_MOCK", False), patch.object(
            ai, "_analyze", lambda content: content
        ):
            sent = ai.analyze_text("12/20 겨울 캠프")
        self.assertIn("12/20 겨울 캠프", sent)


class FakeTable:
    def __init__(self, store, name):
        self.store, self.name = store, name

    def insert(self, rows):
        self.store.setdefault(self.name, []).append(rows)
        return SimpleNamespace(execute=lambda: None)

    upsert = insert


class FakeSupabase:
    def __init__(self):
        self.inserted = {}
        self.uploaded = []

    def table(self, name):
        return FakeTable(self.inserted, name)

    @property
    def storage(self):
        uploaded = self.uploaded
        bucket = SimpleNamespace(upload=lambda path, data, opts: uploaded.append(path))
        return SimpleNamespace(from_=lambda name: bucket)


class SaveCaptureTest(unittest.TestCase):
    RESULT = {
        "source": {"title": "공지"},
        "actions": [{"action_type": "event", "title": "캠프 가기", "datetime": None}],
        "warnings": [],
    }

    def save(self, **kwargs):
        fake = FakeSupabase()
        with patch.object(db, "get_client", lambda: fake):
            capture_id = db.save_capture(self.RESULT, user_id="user-123", **kwargs)
        return fake, capture_id

    def test_글은_Storage에_안_올리고_원문을_저장(self):
        fake, capture_id = self.save(raw_text="12/20 겨울 캠프")
        self.assertEqual(fake.uploaded, [])
        capture = fake.inserted["captures"][0]
        self.assertEqual(capture["id"], capture_id)
        self.assertEqual(capture["input_type"], "text")
        self.assertEqual(capture["raw_text"], "12/20 겨울 캠프")
        self.assertIsNone(capture["image_path"])
        action = fake.inserted["actions"][0][0]
        self.assertEqual((action["capture_id"], action["user_id"]), (capture_id, "user-123"))

    def test_이미지는_Storage에_올리고_경로를_저장(self):
        fake, capture_id = self.save(image_bytes=b"img", mime_type="image/png")
        self.assertEqual(fake.uploaded, [f"{capture_id}.png"])
        capture = fake.inserted["captures"][0]
        self.assertEqual(capture["input_type"], "image")
        self.assertEqual(capture["image_path"], f"{capture_id}.png")
        self.assertIsNone(capture["raw_text"])


class FlakySupabase(FakeSupabase):
    """처음 fail_times 번은 actions 저장에서 연결이 끊긴다 (captures·이미지는 이미 저장된 뒤)"""

    def __init__(self, fail_times):
        super().__init__()
        self.fail_times = fail_times

    def table(self, name):
        table = FakeTable(self.inserted, name)
        if name == "actions" and self.fail_times > 0:
            self.fail_times -= 1

            def broken(rows):
                raise httpx.RemoteProtocolError("Server disconnected")

            table.upsert = broken
        return table


class SaveRetryTest(unittest.TestCase):
    """여러 장을 동시에 저장하다 Supabase 연결이 끊겨도 한 번 더 저장하고, 중복은 안 생긴다"""

    def save(self, fake):
        with patch.object(db, "get_client", lambda: fake):
            return db.save_capture(
                SaveCaptureTest.RESULT, image_bytes=b"img", mime_type="image/png", user_id="u"
            )

    def test_연결이_한_번_끊기면_같은_id로_다시_저장(self):
        fake = FlakySupabase(fail_times=1)
        capture_id = self.save(fake)
        # 첫 시도·두 번째 시도 모두 같은 캡처 id 와 같은 이미지 경로로 덮어쓴다
        self.assertEqual({c["id"] for c in fake.inserted["captures"]}, {capture_id})
        self.assertEqual(set(fake.uploaded), {f"{capture_id}.png"})
        # 행동은 두 번째 시도에 한 번만 저장되고, id 가 정해져 있다
        self.assertEqual(len(fake.inserted["actions"]), 1)
        self.assertTrue(fake.inserted["actions"][0][0]["id"])

    def test_두_번_다_끊기면_실패를_알린다(self):
        with self.assertRaises(httpx.TransportError):
            self.save(FlakySupabase(fail_times=2))


class FakeApiError(Exception):
    """google.genai.errors.APIError 흉내: code 에 HTTP 상태 코드"""

    def __init__(self, code):
        super().__init__(f"{code} error")
        self.code = code


class BusyRetryTest(unittest.TestCase):
    """구글 서버가 바쁘면(503) 기다렸다 다시 부르고, 사용량 초과(429)는 바로 실패"""

    def run_with(self, errors):
        calls, waits = [], []

        def call():
            calls.append(1)
            if errors:
                raise errors.pop(0)
            return "ok"

        try:
            result = ai._retry_when_busy(call, waits=(2, 5), sleep=waits.append)
        except FakeApiError as e:
            result = e.code
        return result, len(calls), waits

    def test_503이면_기다렸다_다시(self):
        self.assertEqual(self.run_with([FakeApiError(503)]), ("ok", 2, [2]))

    def test_계속_503이면_세_번_부르고_포기(self):
        errors = [FakeApiError(503), FakeApiError(503), FakeApiError(503)]
        self.assertEqual(self.run_with(errors), (503, 3, [2, 5]))

    def test_429는_다시_부르지_않음(self):
        self.assertEqual(self.run_with([FakeApiError(429)]), (429, 1, []))


if __name__ == "__main__":
    unittest.main()
