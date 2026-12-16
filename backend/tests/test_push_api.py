"""웹 푸시 구독 API(app/routers/push.py)와 알림 발송 API(app/routers/reminders.py) 테스트.
DB·발송 함수를 가짜로 바꾸고 TestClient 로 실제 요청처럼 부른다.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import config
from app.auth import get_user_id
from app.main import app
from app.routers import reminders as reminders_router
from app.services import push_store

SUB = {
    "endpoint": "https://fcm.googleapis.com/fcm/send/abc",
    "expirationTime": None,  # 브라우저 toJSON() 에 같이 오는 칸 (무시)
    "keys": {"p256dh": "BPkey", "auth": "authkey"},
}


class PushApiBase(unittest.TestCase):
    def setUp(self):
        self.saved = []
        self.deleted = []
        self.patches = [
            patch.object(config, "USE_DB", True),
            patch.object(config, "USE_PUSH", True),
            patch.object(config, "VAPID_PUBLIC_KEY", "PUBLIC"),
            patch.object(push_store, "save_push_subscription", self.fake_save),
            patch.object(push_store, "save_email_only", self.fake_email),
            patch.object(push_store, "delete_push_subscription", self.fake_delete),
        ]
        for p in self.patches:
            p.start()
        app.dependency_overrides[get_user_id] = lambda: "user-1"
        self.client = TestClient(app)

    def tearDown(self):
        for p in self.patches:
            p.stop()
        app.dependency_overrides.clear()

    def fake_save(self, uid, endpoint, keys, email):
        self.saved.append(("push", uid, endpoint, keys, email))
        return {"id": "s1", "endpoint": endpoint, "email": email}

    def fake_email(self, uid, email):
        self.saved.append(("email", uid, email))
        return {"id": "e1", "endpoint": None, "email": email}

    def fake_delete(self, uid, endpoint):
        self.deleted.append((uid, endpoint))
        return endpoint == SUB["endpoint"]


class PublicKeyTest(PushApiBase):
    def test_공개_키(self):
        self.assertEqual(self.client.get("/push-subscriptions/public-key").json(), {"public_key": "PUBLIC"})

    def test_설정이_없으면_503(self):
        with patch.object(config, "USE_PUSH", False):
            self.assertEqual(self.client.get("/push-subscriptions/public-key").status_code, 503)


class SubscribeTest(PushApiBase):
    def test_브라우저_구독_그대로_저장(self):
        res = self.client.post("/push-subscriptions", json=SUB)
        self.assertEqual(res.status_code, 201)
        self.assertEqual(self.saved, [("push", "user-1", SUB["endpoint"], SUB["keys"], None)])

    def test_이메일도_같이(self):
        self.client.post("/push-subscriptions", json={**SUB, "email": " me@example.com "})
        self.assertEqual(self.saved[0][4], "me@example.com")

    def test_이메일만(self):
        res = self.client.post("/push-subscriptions", json={"email": "me@example.com"})
        self.assertEqual(res.status_code, 201)
        self.assertEqual(self.saved, [("email", "user-1", "me@example.com")])

    def test_잘못된_요청은_422(self):
        bad = [
            {},  # 아무것도 없음
            {"endpoint": SUB["endpoint"]},  # keys 없음
            {"keys": SUB["keys"]},  # endpoint 없음
            {**SUB, "endpoint": "http://push.example/abc"},  # https 아님
            {"email": "메일아님"},
            {"endpoint": SUB["endpoint"], "keys": {"p256dh": "", "auth": "a"}},
        ]
        for body in bad:
            with self.subTest(body=body):
                self.assertEqual(self.client.post("/push-subscriptions", json=body).status_code, 422)
        self.assertEqual(self.saved, [])

    def test_DB_설정이_없으면_503(self):
        with patch.object(config, "USE_DB", False):
            self.assertEqual(self.client.post("/push-subscriptions", json=SUB).status_code, 503)


class UnsubscribeTest(PushApiBase):
    def test_알림_끄기(self):
        res = self.client.request("DELETE", "/push-subscriptions", json={"endpoint": SUB["endpoint"]})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.deleted, [("user-1", SUB["endpoint"])])

    def test_없는_구독은_404(self):
        res = self.client.request("DELETE", "/push-subscriptions", json={"endpoint": "https://push.example/none"})
        self.assertEqual(res.status_code, 404)


class SendRemindersApiTest(unittest.TestCase):
    def call(self, secret="s3cret", configured="s3cret", use_push=True, use_email=False, error=None):
        def fake_send():
            if error:
                raise error
            return {"due": 1, "pushed": 1, "emailed": 0, "undelivered": 0, "expired_subscriptions": 0}

        headers = {"X-Reminder-Secret": secret} if secret is not None else {}
        with patch.object(config, "REMINDER_SECRET", configured), patch.object(config, "USE_DB", True), patch.object(
            config, "USE_PUSH", use_push
        ), patch.object(config, "USE_EMAIL", use_email), patch.object(reminders_router, "send_due_reminders", fake_send):
            return TestClient(app).post("/reminders/send", headers=headers)

    def test_비밀_값이_맞으면_발송(self):
        res = self.call()
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["pushed"], 1)

    def test_비밀_값이_틀리거나_없으면_401(self):
        self.assertEqual(self.call(secret="wrong").status_code, 401)
        self.assertEqual(self.call(secret=None).status_code, 401)

    def test_서버에_비밀_값이_없으면_503(self):
        self.assertEqual(self.call(configured="").status_code, 503)

    def test_보낼_방법이_없으면_503(self):
        self.assertEqual(self.call(use_push=False, use_email=False).status_code, 503)

    def test_오류는_500(self):
        res = self.call(error=RuntimeError("DB 비밀 내용"))
        self.assertEqual(res.status_code, 500)
        self.assertNotIn("비밀", res.json()["detail"])


if __name__ == "__main__":
    unittest.main()
