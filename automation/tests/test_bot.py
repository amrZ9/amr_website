"""Offline tests for Mr. Blog: no network calls are made."""

import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import HTTPServer
from unittest import mock

os.environ.setdefault("TELEGRAM_WEBHOOK_SECRET", "test-secret")
os.environ.setdefault("TELEGRAM_ALLOWED_CHAT_ID", "111")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import content, notion, tg  # noqa: E402


def as_api_block(block):
    """Turn a block we would send to Notion into what Notion's API returns."""
    kind = block["type"]
    data = dict(block[kind])
    for key in ("rich_text", "caption"):
        if key in data:
            data[key] = [
                {**item, "plain_text": item["text"]["content"], "href": (item["text"].get("link") or {}).get("url")}
                for item in data[key]
            ]
    if kind == "table_row":
        data["cells"] = [
            [{**i, "plain_text": i["text"]["content"], "href": None} for i in cell] for cell in data["cells"]
        ]
    children = data.pop("children", [])
    return {
        "id": f"id-{id(block)}",
        "type": kind,
        kind: data,
        "has_children": bool(children),
        "_children": [as_api_block(c) for c in children],
    }


class SlugTests(unittest.TestCase):
    def test_path_traversal_is_neutralised(self):
        self.assertEqual(content.slugify("../../src/app/page"), "src-app-page")
        self.assertNotIn("/", content.slugify("a/b\\c"))

    def test_unicode_and_reserved(self):
        self.assertEqual(content.slugify("Café Growth: 10× Faster!"), "cafe-growth-10-faster")
        self.assertTrue(content.slugify("rss").startswith("post-"))
        self.assertTrue(content.slugify("").startswith("post-"))


class FrontmatterTests(unittest.TestCase):
    def test_round_trip_with_hostile_values(self):
        meta = {
            "description": 'Has "quotes", a colon: and\na newline',
            "primaryKeyword": 'growth "hacks"',
            "tags": ["R&D, Ops", "Growth"],
            "secondaryKeywords": ["a", "a", "b"],
        }
        text = content.build_post_file(
            'Title with "quotes": yes', meta, "Body", notion_id="abc", published_date="2026-01-02"
        )
        parsed = content.parse_frontmatter(text)
        self.assertEqual(parsed["title"], 'Title with "quotes": yes')
        self.assertEqual(parsed["description"], 'Has "quotes", a colon: and a newline')
        self.assertEqual(parsed["tags"], ["R&D, Ops", "Growth"])
        self.assertEqual(parsed["secondaryKeywords"], ["a", "b"])
        self.assertEqual(parsed["date"], "2026-01-02")
        self.assertEqual(parsed["notionId"], "abc")
        self.assertEqual(parsed["published"], True)

    def test_validation_blocks_bad_posts(self):
        body = "word " * 200
        self.assertTrue(content.validate_for_publish("", "ok-slug", body))
        self.assertTrue(content.validate_for_publish("T", "Bad Slug", body))
        self.assertTrue(content.validate_for_publish("T", "ok", "too short"))
        self.assertTrue(content.validate_for_publish("T", "ok", "# H1\n" + body))
        self.assertTrue(content.validate_for_publish("T", "ok", body + " [LINK]"))
        self.assertEqual(content.validate_for_publish("T", "ok-slug", body), [])


class NotionRoundTripTests(unittest.TestCase):
    MD = """Intro with **bold**, *italic*, `code`, ~~gone~~ and a [link](/about) plus [ext](https://example.com).

## Heading two

### Heading three

> A quotable line.

- one
- two
   - nested
1. first
2. second
- [x] done

| A | B |
|---|---|
| 1 | 2 |

```python
print("hi")
```

---

Final paragraph."""

    def test_markdown_survives_notion(self):
        blocks = [as_api_block(b) for b in notion.markdown_to_blocks(self.MD)]
        children = {}

        def collect(items):
            for b in items:
                children[b["id"]] = b.pop("_children")
                collect(children[b["id"]])

        collect(blocks)
        with mock.patch.object(notion, "list_children", side_effect=lambda bid: children[bid]):
            md = notion.blocks_to_markdown(blocks)
        for expected in [
            "**bold**", "*italic*", "`code`", "~~gone~~", "[link](/about)", "[ext](https://example.com)",
            "## Heading two", "### Heading three", "> A quotable line.", "- one\n- two\n   - nested",
            "1. first\n2. second", "- [x] done", "| A | B |", "| 1 | 2 |", '```python\nprint("hi")\n```',
            "---", "Final paragraph.",
        ]:
            self.assertIn(expected, md, msg=f"missing {expected!r} in:\n{md}")

    def test_long_text_is_chunked_not_truncated(self):
        blocks = notion.markdown_to_blocks("x" * 4500)
        rich = blocks[0]["paragraph"]["rich_text"]
        self.assertEqual(sum(len(r["text"]["content"]) for r in rich), 4500)
        self.assertTrue(all(len(r["text"]["content"]) <= 2000 for r in rich))

    def test_many_blocks_are_appended_in_batches(self):
        md = "\n\n".join(f"Paragraph {i}" for i in range(230))
        calls = []

        def fake_request(method, path, **kwargs):
            calls.append(kwargs)
            return {"id": "pg"}

        with mock.patch.object(notion, "_request", side_effect=fake_request):
            notion.create_page("T", "t", "Draft", notion.markdown_to_blocks(md))
        self.assertEqual([len(k["json"]["children"]) for k in calls], [100, 100, 30])


class TelegramTests(unittest.TestCase):
    def test_escape(self):
        self.assertEqual(tg.esc("R&D <b>"), "R&amp;D &lt;b&gt;")

    def test_split_long_messages(self):
        parts = tg._split("line\n" * 2000)
        self.assertTrue(all(len(p) <= tg.MAX_MESSAGE for p in parts))
        self.assertEqual("".join(parts).count("line"), 2000)


class WebhookSecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from api import telegram

        cls.telegram = telegram
        cls.server = HTTPServer(("127.0.0.1", 0), telegram.handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/api/telegram"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def post(self, body, secret=None):
        headers = {"Content-Type": "application/json"}
        if secret:
            headers["X-Telegram-Bot-Api-Secret-Token"] = secret
        req = urllib.request.Request(self.url, data=json.dumps(body).encode(), headers=headers)
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status
        except urllib.error.HTTPError as err:
            return err.code

    def test_rejects_missing_or_wrong_secret(self):
        forged = {"update_id": 1, "callback_query": {"id": "x", "data": "go:abc", "message": {"chat": {"id": 111}}}}
        with mock.patch.object(self.telegram, "handle_callback") as handled:
            self.assertEqual(self.post(forged), 401)
            self.assertEqual(self.post(forged, "wrong"), 401)
            handled.assert_not_called()

    def test_ignores_other_chats(self):
        with mock.patch.object(self.telegram, "handle_message") as handled, \
                mock.patch.object(self.telegram.notion, "BotState") as state:
            body = {"update_id": 2, "message": {"chat": {"id": 999}, "text": "hi"}}
            self.assertEqual(self.post(body, "test-secret"), 200)
            handled.assert_not_called()
            state.assert_not_called()

    def test_duplicate_updates_are_processed_once(self):
        seen_ids = set()

        class FakeState:
            def seen(self, uid):
                return uid in seen_ids

            def mark(self, uid):
                seen_ids.add(uid)

        with mock.patch.object(self.telegram, "handle_message") as handled, \
                mock.patch.object(self.telegram.notion, "BotState", FakeState):
            body = {"update_id": 3, "message": {"chat": {"id": 111}, "text": "hi"}}
            self.post(body, "test-secret")
            self.post(body, "test-secret")
            self.assertEqual(handled.call_count, 1)

    def test_first_private_chat_claims_the_bot_when_no_chat_id_is_set(self):
        store = {}

        class FakeState:
            def get(self, key, default=None):
                return store.get(key, default)

            def set(self, key, value):
                store[key] = value

            def seen(self, uid):
                return False

            def mark(self, uid):
                pass

        with mock.patch.object(self.telegram.config, "TELEGRAM_ALLOWED_CHAT_ID", ""), \
                mock.patch.object(self.telegram.notion, "BotState", FakeState), \
                mock.patch.object(self.telegram, "send"), \
                mock.patch.object(self.telegram, "handle_message") as handled:
            group = {"update_id": 9, "message": {"chat": {"id": 7, "type": "group"}, "text": "hi"}}
            self.post(group, "test-secret")
            self.assertNotIn("ownerChatId", store)
            mine = {"update_id": 10, "message": {"chat": {"id": 555, "type": "private"}, "text": "hi"}}
            self.post(mine, "test-secret")
            self.assertEqual(store["ownerChatId"], 555)
            stranger = {"update_id": 11, "message": {"chat": {"id": 666, "type": "private"}, "text": "hi"}}
            self.post(stranger, "test-secret")
            self.assertEqual(handled.call_count, 1)
            self.assertEqual(store["ownerChatId"], 555)


if __name__ == "__main__":
    unittest.main()


class SelfSetupTests(unittest.TestCase):
    def test_secret_is_derived_from_token_when_not_set(self):
        import importlib

        from lib import config

        with mock.patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": "123:abc", "TELEGRAM_WEBHOOK_SECRET": ""}):
            first = importlib.reload(config).TELEGRAM_WEBHOOK_SECRET
            second = importlib.reload(config).TELEGRAM_WEBHOOK_SECRET
        with mock.patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": "999:other", "TELEGRAM_WEBHOOK_SECRET": ""}):
            other = importlib.reload(config).TELEGRAM_WEBHOOK_SECRET
        importlib.reload(config)
        self.assertEqual(first, second)
        self.assertNotEqual(first, other)
        self.assertRegex(first, r"^[A-Za-z0-9_-]{32,256}$")

    def test_registers_production_url_with_secret(self):
        from lib import config, setup

        calls = []
        with mock.patch.object(config, "TELEGRAM_BOT_TOKEN", "t"), \
             mock.patch.object(config, "BOT_PUBLIC_URL", "mr-blog.vercel.app"), \
             mock.patch.object(setup, "_call", side_effect=lambda m, p: calls.append((m, p)) or {"ok": True}):
            setup.ensure_webhook("evil.example.com", force=True)
        method, payload = calls[0]
        self.assertEqual(method, "setWebhook")
        self.assertEqual(payload["url"], "https://mr-blog.vercel.app/api/telegram")
        self.assertEqual(payload["secret_token"], config.TELEGRAM_WEBHOOK_SECRET)
        self.assertEqual(calls[1][0], "setMyCommands")

    def test_unauthenticated_post_triggers_reregistration(self):
        from api import telegram
        from http.server import HTTPServer

        server = HTTPServer(("127.0.0.1", 0), telegram.handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with mock.patch.object(telegram.setup, "ensure_webhook") as ensure:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{server.server_port}/api/telegram", data=b"{}",
                    headers={"Content-Type": "application/json"},
                )
                with self.assertRaises(urllib.error.HTTPError):
                    urllib.request.urlopen(req)
                ensure.assert_called_once()
        finally:
            server.shutdown()
