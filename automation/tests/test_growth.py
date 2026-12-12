"""Tests for the growth features: subscribe endpoint, daily cron, launch kit, internal links, refresh."""

import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import HTTPServer
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("TELEGRAM_BOT_TOKEN", "123:abc")
os.environ.setdefault("TELEGRAM_WEBHOOK_SECRET", "test-secret")
os.environ.setdefault("TELEGRAM_ALLOWED_CHAT_ID", "111")

from api import telegram  # noqa: E402
from lib import subscribers, writer  # noqa: E402
from lib.tg import Deadline  # noqa: E402


class Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), telegram.handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}/api/telegram"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def call(self, method, query="", body=None, headers=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + query, data=data, method=method,
                                     headers={"Content-Type": "application/json", **(headers or {})})
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, dict(resp.headers), json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as err:
            return err.code, dict(err.headers), json.loads(err.read() or b"{}")


class SubscribeTests(Server):
    ORIGIN = {"Origin": "https://www.amrz9.com", "X-Forwarded-For": "1.2.3.4"}

    def setUp(self):
        subscribers._recent.clear()

    def test_valid_email_is_saved_and_owner_notified(self):
        with mock.patch.object(subscribers, "add", return_value={"ok": True, "new": True, "count": 3}) as add, \
             mock.patch.object(telegram, "send") as send:
            status, headers, body = self.call("POST", "?action=subscribe",
                                              {"email": "a@b.co", "source": "/blog/x"}, self.ORIGIN)
        self.assertEqual(status, 200)
        self.assertTrue(body["ok"])
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), "https://www.amrz9.com")
        add.assert_called_once_with("a@b.co", "/blog/x")
        self.assertIn("3 total", send.call_args.args[1])

    def test_honeypot_and_foreign_origin_are_dropped(self):
        with mock.patch.object(subscribers, "add") as add:
            self.call("POST", "?action=subscribe", {"email": "a@b.co", "website": "spam"}, self.ORIGIN)
            status, headers, _ = self.call("POST", "?action=subscribe", {"email": "a@b.co"},
                                           {"Origin": "https://evil.example"})
        add.assert_not_called()
        self.assertEqual(status, 429)
        self.assertNotIn("Access-Control-Allow-Origin", headers)

    def test_preflight(self):
        status, headers, _ = self.call("OPTIONS", "?action=subscribe", None, self.ORIGIN)
        self.assertEqual(status, 204)
        self.assertIn("POST", headers.get("Access-Control-Allow-Methods", ""))

    def test_email_validation_and_dedupe(self):
        store = {"emails": [{"email": "old@x.io"}]}
        with mock.patch.object(subscribers, "_store", return_value=("page", store)), \
             mock.patch.object(subscribers.notion, "update_props") as update:
            self.assertFalse(subscribers.add("not-an-email", "s")["ok"])
            self.assertFalse(subscribers.add("<script>@x.io", "s")["ok"])
            self.assertFalse(subscribers.add("OLD@x.io", "s").get("new"))
            self.assertTrue(subscribers.add("New@X.io ", "s")["new"])
        self.assertEqual(store["emails"][-1]["email"], "new@x.io")
        update.assert_called_once()

    def test_rate_limit(self):
        for _ in range(5):
            self.assertFalse(subscribers.rate_limited("9.9.9.9"))
        self.assertTrue(subscribers.rate_limited("9.9.9.9"))


class CronTests(Server):
    def test_only_vercel_cron_can_trigger(self):
        with mock.patch.object(telegram, "run_daily", return_value={"published": 0}) as run:
            status, _, _ = self.call("GET", "?cron=daily", headers={"User-Agent": "curl/8"})
            self.assertEqual(status, 401)
            status, _, body = self.call("GET", "?cron=daily", headers={"User-Agent": "vercel-cron/1.0"})
        self.assertEqual(status, 200)
        run.assert_called_once()

    def test_runs_once_a_day_and_publishes_scheduled_posts(self):
        class FakeState:
            data = {}

            def get(self, k, d=None):
                return self.data.get(k, d)

            def set(self, k, v):
                self.data[k] = v

        ready = {"id": "p1", "properties": {"Title": {"title": [{"plain_text": "Scheduled"}]}}}
        with mock.patch.object(telegram.notion, "BotState", FakeState), \
             mock.patch.object(telegram.notion, "scheduled_ready", return_value=[ready]), \
             mock.patch.object(telegram.notion, "recent_drafts", return_value=[]), \
             mock.patch.object(telegram.writer, "learn_from_published", return_value=[]), \
             mock.patch.object(telegram, "send"), \
             mock.patch.object(telegram, "send_weekly_nudge"), \
             mock.patch.object(telegram, "do_publish") as publish:
            first = telegram.run_daily(Deadline(280))
            second = telegram.run_daily(Deadline(280))
        self.assertEqual(first["published"], 1)
        self.assertIn("skipped", second)
        self.assertEqual(publish.call_args.args[1], "p1")
        self.assertFalse(publish.call_args.kwargs.get("review", True))  # scheduled posts don't wait


class LaunchKitTests(unittest.TestCase):
    def test_link_is_always_present(self):
        kit = {"linkedin": "Hook\n\nFull post: [LINK]", "xThread": ["one", "two", "three"], "share": "Read this"}
        with mock.patch.object(writer.llm, "generate_json", return_value=kit):
            out = writer.distribution_kit("T", "D", "body", "https://www.amrz9.com/blog/t", Deadline(200))
        self.assertIn("https://www.amrz9.com/blog/t", out["linkedin"])
        self.assertIn("https://www.amrz9.com/blog/t", out["xThread"][-1])
        self.assertIn("https://www.amrz9.com/blog/t", out["share"])

    def test_falls_back_to_writer_caption(self):
        with mock.patch.object(writer.llm, "generate_json", side_effect=writer.llm.LLMError("down")):
            out = writer.distribution_kit("T", "D", "b", "https://x/y", Deadline(200), fallback="Read: [LINK]")
        self.assertEqual(out["linkedin"], "Read: https://x/y")


OLD_POST = ('---\ntitle: "Old"\ndate: "2025-01-01"\nnotionId: "n-old"\n---\n\n'
            "Hook.\n\nGrowth teams fail when nobody owns the funnel.\n\n## Section\n\nMore text here.\n")


class BacklinkTests(unittest.TestCase):
    def run_suggest(self, edit):
        posts = [{"title": "Old", "url": "/blog/old", "description": "d"},
                 {"title": "New", "url": "/blog/new", "description": "d"}]
        with mock.patch.object(writer.github, "existing_posts", return_value=posts), \
             mock.patch.object(writer.github, "get_file", return_value={"text": OLD_POST}), \
             mock.patch.object(writer.llm, "generate_json", side_effect=[{"picks": ["/blog/old", "/blog/new"]}, edit]):
            return writer.suggest_backlinks("new", "New", "about", Deadline(280))

    def test_valid_light_edit_is_proposed(self):
        edits = self.run_suggest({"find": "nobody owns the funnel", "replace": "nobody [owns the funnel](/blog/new)"})
        self.assertEqual(len(edits), 1)
        self.assertEqual(edits[0]["path"], "content/blog/old.md")

    def test_invented_or_heavy_edits_are_rejected(self):
        self.assertEqual(self.run_suggest({"find": "text not in the post", "replace": "[x](/blog/new)"}), [])
        self.assertEqual(self.run_suggest({"find": "nobody owns the funnel", "replace": "[x](/blog/other)"}), [])
        self.assertEqual(self.run_suggest({"find": "## Section", "replace": "## [Section](/blog/new)"}), [])

    def test_apply_commits_and_mirrors_to_notion(self):
        edit = {"path": "content/blog/old.md", "slug": "old", "title": "Old",
                "find": "nobody owns the funnel", "replace": "nobody [owns the funnel](/blog/new)"}
        commits = []
        with mock.patch.object(writer.github, "get_file", return_value={"text": OLD_POST}), \
             mock.patch.object(writer.github, "commit_files", side_effect=lambda f, m: commits.append(f)), \
             mock.patch.object(writer.notion, "replace_text_in_page", return_value=True) as mirror:
            result = writer.apply_backlinks([edit], "New")
        self.assertEqual(result, {"applied": ["Old"], "notion_missed": []})
        self.assertIn(b"[owns the funnel](/blog/new)", commits[0]["content/blog/old.md"])
        mirror.assert_called_once_with("n-old", edit["find"], edit["replace"])


class RefreshAdoptionTests(unittest.TestCase):
    def test_hand_written_post_can_be_adopted_only_when_named(self):
        hand = {"sha": "1", "text": '---\ntitle: "Mine"\ndate: "2025-01-01"\n---\n\nx'}
        with mock.patch.object(writer.github, "get_file", side_effect=lambda p: hand if p.endswith("/mine.md") else None):
            self.assertEqual(writer._resolve_slug("mine", "page-9", adopt="mine")[0], "mine")
            self.assertEqual(writer._resolve_slug("mine", "page-9")[0], "mine-2")


if __name__ == "__main__":
    unittest.main()
