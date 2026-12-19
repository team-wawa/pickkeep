"""원본·행동 API 테스트 (app/routers/captures.py, app/routers/actions.py 의 PATCH·DELETE).
DB 함수(capture_store)를 메모리 가짜로 바꾸고, 실제 HTTP 요청처럼 TestClient 로 부른다.
backend 폴더에서: python -m unittest discover -s tests"""

import copy
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import config
from app.auth import get_user_id
from app.main import app
from app.services import capture_store

ME = "user-1"
OTHER = "user-2"
CAP = "11111111-1111-1111-1111-111111111111"
OTHER_CAP = "22222222-2222-2222-2222-222222222222"
ACT_DATED = "aaaaaaaa-0000-0000-0000-000000000001"
ACT_UNDATED = "aaaaaaaa-0000-0000-0000-000000000002"
ACT_OTHER = "aaaaaaaa-0000-0000-0000-000000000003"
MISSING = "99999999-9999-9999-9999-999999999999"


def action(id_, capture_id, user_id, **extra):
    row = {
        "id": id_,
        "capture_id": capture_id,
        "user_id": user_id,
        "action_type": "payment",
        "title": "참가비 입금하기",
        "datetime": None,
        "all_day": False,
        "location": None,
        "evidence": "참가비는 12/12까지",
        "confidence": "medium",
        "lead_time_minutes": None,
        "lead_time_reason": "",
        "quick_actions": [],
        "requirements": [],
        "status": "todo",
        "notify_at": None,
        "edited_by_user": False,
        "capacity": None,
    }
    row.update(extra)
    return row


class FakeStore:
    """capture_store 흉내. user_id 가 다르면 없는 것처럼 다룬다."""

    def __init__(self):
        self.captures = {
            CAP: {
                "id": CAP,
                "user_id": ME,
                "input_type": "image",
                "image_path": f"{CAP}.png",
                "category": "notice",
                "title": "겨울 캠프 공지",
                "summary": "참가 신청과 입금 안내",
                "organizer": "학생회",
                "area_tag": None,
                "warnings": [],
                "raw_text": None,
                "ai_raw": {"secret": "AI 원본"},
                "created_at": "2026-12-10T10:00:00+00:00",
            },
            OTHER_CAP: {"id": OTHER_CAP, "user_id": OTHER, "title": "남의 공지", "image_path": None},
        }
        self.actions = {
            ACT_DATED: action(
                ACT_DATED, CAP, ME, datetime="2026-12-12T14:59:00+00:00", lead_time_minutes=1440
            ),
            ACT_UNDATED: action(ACT_UNDATED, CAP, ME, action_type="other", title="준비물 챙기기"),
            ACT_OTHER: action(ACT_OTHER, OTHER_CAP, OTHER),
        }
        self.updates = []
        self.removed_images = []
        self.fail = False

    def _check(self):
        if self.fail:
            raise RuntimeError("DB 연결 실패: 비밀 내용")

    def get_action(self, uid, aid):
        self._check()
        row = self.actions.get(aid)
        return copy.deepcopy(row) if row and row["user_id"] == uid else None

    def update_action(self, uid, aid, changes):
        self._check()
        row = self.actions.get(aid)
        if not row or row["user_id"] != uid:
            return None
        self.updates.append(dict(changes))
        row.update(changes)
        return copy.deepcopy(row)

    def insert_action(self, row):
        self._check()
        saved = action("new-id", row["capture_id"], row["user_id"])
        saved.update({"lead_time_reason": "", "evidence": None, "confidence": None})
        saved.update(row)
        self.actions["new-id"] = saved
        return copy.deepcopy(saved)

    def delete_action(self, uid, aid):
        self._check()
        row = self.actions.get(aid)
        if not row or row["user_id"] != uid:
            return False
        del self.actions[aid]
        return True

    def get_capture(self, uid, cid):
        self._check()
        row = self.captures.get(cid)
        if not row or row["user_id"] != uid:
            return None
        result = copy.deepcopy(row)
        result["actions"] = [copy.deepcopy(a) for a in self.actions.values() if a["capture_id"] == cid]
        return result

    def capture_exists(self, uid, cid):
        self._check()
        row = self.captures.get(cid)
        return bool(row and row["user_id"] == uid)

    def update_capture(self, uid, cid, changes):
        self._check()
        row = self.captures.get(cid)
        if not row or row["user_id"] != uid:
            return False
        row.update(changes)
        return True

    def delete_capture(self, uid, cid):
        self._check()
        row = self.captures.get(cid)
        if not row or row["user_id"] != uid:
            return None
        del self.captures[cid]
        self.actions = {k: v for k, v in self.actions.items() if v["capture_id"] != cid}
        return row

    def image_url(self, path):
        return f"https://signed.example/{path}" if path else None

    def remove_image(self, path):
        self.removed_images.append(path)


class ApiTestBase(unittest.TestCase):
    use_db = True
    user = ME

    def setUp(self):
        self.store = FakeStore()
        names = [
            "get_action", "update_action", "insert_action", "delete_action", "get_capture",
            "capture_exists", "update_capture", "delete_capture", "image_url", "remove_image",
        ]
        self.patches = [patch.object(capture_store, n, getattr(self.store, n)) for n in names]
        self.patches.append(patch.object(config, "USE_DB", self.use_db))
        for p in self.patches:
            p.start()
        app.dependency_overrides[get_user_id] = lambda: self.user
        self.client = TestClient(app)

    def tearDown(self):
        for p in self.patches:
            p.stop()
        app.dependency_overrides.clear()


class UpdateActionTest(ApiTestBase):
    def test_완료_체크(self):
        res = self.client.patch(f"/actions/{ACT_DATED}", json={"status": "done"})
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["status"], "done")
        self.assertEqual(self.store.actions[ACT_DATED]["status"], "done")
        # 상세 칸도 같이 온다 (프론트 toActionDetail)
        for field in ("evidence", "quick_actions", "requirements", "edited_by_user", "capacity"):
            self.assertIn(field, body)
        self.assertNotIn("user_id", body)

    def test_보낸_칸만_바꿈(self):
        self.client.patch(f"/actions/{ACT_DATED}", json={"capacity": 25, "edited_by_user": True})
        self.assertEqual(self.store.updates[-1], {"capacity": 25, "edited_by_user": True})

    def test_날짜만_바꾸면_알림_시점은_그대로(self):
        self.client.patch(f"/actions/{ACT_DATED}", json={"datetime": "2026-12-20T18:00:00+09:00"})
        self.assertEqual(self.store.updates[-1], {"datetime": "2026-12-20T18:00:00+09:00"})
        self.assertEqual(self.store.actions[ACT_DATED]["lead_time_minutes"], 1440)

    def test_날짜가_새로_생기면_기본_알림_시점(self):
        res = self.client.patch(f"/actions/{ACT_UNDATED}", json={"datetime": "2026-12-20T18:00:00+09:00"})
        self.assertEqual(res.json()["lead_time_minutes"], 1440)  # other 기본값 1일 전
        self.assertEqual(res.json()["lead_time_reason"], "기본 알림 시점")

    def test_사용자가_보낸_알림_시점은_그대로(self):
        self.client.patch(
            f"/actions/{ACT_UNDATED}",
            json={"datetime": "2026-12-20T18:00:00+09:00", "lead_time_minutes": 60},
        )
        self.assertEqual(self.store.actions[ACT_UNDATED]["lead_time_minutes"], 60)

    def test_날짜를_지우면_알림_없음(self):
        self.client.patch(f"/actions/{ACT_DATED}", json={"datetime": None})
        self.assertIsNone(self.store.actions[ACT_DATED]["lead_time_minutes"])

    def test_시간대_없는_날짜는_한국_시간(self):
        self.client.patch(f"/actions/{ACT_DATED}", json={"datetime": "2026-12-20T18:00:00"})
        self.assertEqual(self.store.updates[-1]["datetime"], "2026-12-20T18:00:00+09:00")

    def test_빈_요청은_400(self):
        self.assertEqual(self.client.patch(f"/actions/{ACT_DATED}", json={}).status_code, 400)

    def test_비울_수_없는_칸에_null은_400(self):
        res = self.client.patch(f"/actions/{ACT_DATED}", json={"title": None})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.store.updates, [])

    def test_모르는_칸은_422(self):
        res = self.client.patch(f"/actions/{ACT_DATED}", json={"user_id": OTHER})
        self.assertEqual(res.status_code, 422)

    def test_잘못된_값은_422(self):
        for body in ({"status": "finished"}, {"lead_time_minutes": -1}, {"action_type": "party"}, {"capacity": -3}):
            with self.subTest(body=body):
                self.assertEqual(self.client.patch(f"/actions/{ACT_DATED}", json=body).status_code, 422)

    def test_남의_행동은_404(self):
        res = self.client.patch(f"/actions/{ACT_OTHER}", json={"status": "done"})
        self.assertEqual(res.status_code, 404)
        self.assertEqual(self.store.actions[ACT_OTHER]["status"], "todo")

    def test_없는_행동은_404(self):
        self.assertEqual(self.client.patch(f"/actions/{MISSING}", json={"status": "done"}).status_code, 404)

    def test_id_형식이_틀리면_422(self):
        self.assertEqual(self.client.patch("/actions/abc", json={"status": "done"}).status_code, 422)

    def test_DB_오류는_500이고_내부_내용은_숨김(self):
        self.store.fail = True
        res = self.client.patch(f"/actions/{ACT_DATED}", json={"status": "done"})
        self.assertEqual(res.status_code, 500)
        self.assertNotIn("비밀", res.json()["detail"])


class DeleteActionTest(ApiTestBase):
    def test_삭제하면_JSON_응답(self):
        res = self.client.delete(f"/actions/{ACT_DATED}")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"id": ACT_DATED, "deleted": True})
        self.assertNotIn(ACT_DATED, self.store.actions)

    def test_남의_행동은_404(self):
        self.assertEqual(self.client.delete(f"/actions/{ACT_OTHER}").status_code, 404)
        self.assertIn(ACT_OTHER, self.store.actions)


class CreateActionTest(ApiTestBase):
    def test_제목만_보내도_추가(self):
        res = self.client.post(f"/captures/{CAP}/actions", json={"title": "회비 내기"})
        self.assertEqual(res.status_code, 201)
        body = res.json()
        self.assertEqual(body["action_type"], "other")
        self.assertTrue(body["edited_by_user"])
        self.assertEqual(body["confidence"], "high")
        self.assertIsNone(body["lead_time_minutes"])  # 날짜가 없으면 알림 없음
        self.assertEqual(self.store.actions["new-id"]["user_id"], ME)
        self.assertEqual(self.store.actions["new-id"]["capture_id"], CAP)

    def test_날짜가_있으면_종류별_기본_알림_시점(self):
        body = self.client.post(
            f"/captures/{CAP}/actions",
            json={"title": "신청서 내기", "action_type": "submission", "datetime": "2026-12-20T18:00:00+09:00"},
        ).json()
        self.assertEqual(body["lead_time_minutes"], 4320)

    def test_제목이_없으면_422(self):
        self.assertEqual(self.client.post(f"/captures/{CAP}/actions", json={}).status_code, 422)

    def test_남의_원본에는_추가_못함(self):
        res = self.client.post(f"/captures/{OTHER_CAP}/actions", json={"title": "끼어들기"})
        self.assertEqual(res.status_code, 404)
        self.assertNotIn("new-id", self.store.actions)


class GetCaptureTest(ApiTestBase):
    def test_원본과_행동_상세(self):
        res = self.client.get(f"/captures/{CAP}")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["title"], "겨울 캠프 공지")
        self.assertEqual(body["image_url"], f"https://signed.example/{CAP}.png")
        self.assertEqual(len(body["actions"]), 2)
        self.assertIn("evidence", body["actions"][0])

    def test_날짜_있는_행동이_먼저(self):
        body = self.client.get(f"/captures/{CAP}").json()
        self.assertEqual([a["id"] for a in body["actions"]], [ACT_DATED, ACT_UNDATED])

    def test_내부_칸은_보내지_않음(self):
        body = self.client.get(f"/captures/{CAP}").json()
        for field in ("user_id", "ai_raw", "image_path"):
            self.assertNotIn(field, body)

    def test_남의_원본은_404(self):
        self.assertEqual(self.client.get(f"/captures/{OTHER_CAP}").status_code, 404)


class UpdateCaptureTest(ApiTestBase):
    def test_제목_수정하면_상세를_돌려줌(self):
        res = self.client.patch(f"/captures/{CAP}", json={"title": "MT 공지"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["title"], "MT 공지")
        self.assertEqual(len(res.json()["actions"]), 2)

    def test_빈_요청은_400(self):
        self.assertEqual(self.client.patch(f"/captures/{CAP}", json={}).status_code, 400)

    def test_제목을_비우면_400(self):
        self.assertEqual(self.client.patch(f"/captures/{CAP}", json={"title": None}).status_code, 400)

    def test_고칠_수_없는_칸은_422(self):
        self.assertEqual(self.client.patch(f"/captures/{CAP}", json={"category": "chat"}).status_code, 422)

    def test_남의_원본은_404(self):
        res = self.client.patch(f"/captures/{OTHER_CAP}", json={"title": "가로채기"})
        self.assertEqual(res.status_code, 404)
        self.assertEqual(self.store.captures[OTHER_CAP]["title"], "남의 공지")


class DeleteCaptureTest(ApiTestBase):
    def test_원본_행동_이미지_삭제(self):
        res = self.client.delete(f"/captures/{CAP}")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"id": CAP, "deleted": True})
        self.assertNotIn(CAP, self.store.captures)
        self.assertEqual(self.store.removed_images, [f"{CAP}.png"])

    def test_남의_원본은_404(self):
        self.assertEqual(self.client.delete(f"/captures/{OTHER_CAP}").status_code, 404)
        self.assertEqual(self.store.removed_images, [])


class NoDbTest(ApiTestBase):
    use_db = False
    user = None

    def test_DB_설정이_없으면_503(self):
        self.assertEqual(self.client.get(f"/captures/{CAP}").status_code, 503)
        self.assertEqual(self.client.patch(f"/actions/{ACT_DATED}", json={"status": "done"}).status_code, 503)


if __name__ == "__main__":
    unittest.main()
