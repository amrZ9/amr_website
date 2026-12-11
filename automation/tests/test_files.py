"""Files Amr sends to keep with an idea in Notion."""

import os
import sys
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("TELEGRAM_BOT_TOKEN", "123:abc")
os.environ.setdefault("TELEGRAM_WEBHOOK_SECRET", "test-secret")
os.environ.setdefault("TELEGRAM_ALLOWED_CHAT_ID", "111")

from api import telegram  # noqa: E402
from lib import files, notion  # noqa: E402
from lib.tg import Deadline  # noqa: E402

IDEAS = [{"id": "dune", "title": "Why Dune Will Lose to Doomsday at the Box Office"},
         {"id": "mba", "title": "Is an MBA Actually Worth It? An Honest Take"}]


class FakeState:
    def __init__(self, **data):
        self.data = dict(data)

    def get(self, k, d=None):
        return self.data.get(k, d)

    def set(self, k, v):
        self.data[k] = v

    def save(self):
        pass


class MatchingTests(unittest.TestCase):
    def test_detects_upload_requests(self):
        self.assertTrue(files.wants_upload("Hey upload this file under the idea Dune"))
        self.assertTrue(files.wants_upload("save that pdf to the MBA one"))
        self.assertFalse(files.wants_upload("Marvel will save the franchise with Doom"))

    def test_picks_the_named_idea(self):
        self.assertEqual(files.pick_target("upload this under the Dune idea", IDEAS, None)["id"], "dune")
        self.assertEqual(files.pick_target("put this file in MBA", IDEAS, None)["id"], "mba")

    def test_current_conversation_and_unclear(self):
        self.assertEqual(files.pick_target("save this to the current idea", IDEAS, "mba")["id"], "mba")
        self.assertIsNone(files.pick_target("upload this file", IDEAS, None))


class UploadFlowTests(unittest.TestCase):
    def _patches(self, state, ideas=IDEAS):
        return [
            mock.patch.object(telegram, "file_targets", return_value=list(ideas)),
            mock.patch.object(telegram, "typing"),
            mock.patch.object(telegram, "download_file", return_value=(b"%PDF-1.7", "application/pdf")),
            mock.patch.object(telegram.notion, "upload_file", return_value="up1"),
            mock.patch.object(telegram.notion, "attach_file"),
            mock.patch.object(telegram, "send"),
        ]

    def _run(self, msg, state):
        patches = self._patches(state)
        mocks = [p.start() for p in patches]
        try:
            telegram.handle_message({"chat": {"id": 111}, **msg}, state, Deadline(200))
        finally:
            for p in patches:
                p.stop()
        return {"upload": mocks[3], "attach": mocks[4], "send": mocks[5]}

    def test_caption_names_the_idea(self):
        msg = {"caption": "Hey upload this file under the idea Dune",
               "document": {"file_id": "f1", "file_name": "box-office.pdf", "mime_type": "application/pdf", "file_size": 900}}
        m = self._run(msg, FakeState())
        m["upload"].assert_called_once_with(b"%PDF-1.7", "box-office.pdf", "application/pdf")
        self.assertEqual(m["attach"].call_args.args[:3], ("dune", "up1", "application/pdf"))
        self.assertIn("Saved", m["send"].call_args.args[1])

    def test_next_message_after_sending_a_file(self):
        state = FakeState(lastFile={"kind": "document", "file_id": "f2", "name": "notes.docx",
                                    "mime": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                    "size": 10, "at": time.time()})
        m = self._run({"text": "upload that under the MBA idea"}, state)
        self.assertEqual(m["attach"].call_args.args[0], "mba")
        self.assertIsNone(state.get("lastFile"))

    def test_unclear_target_asks_with_buttons_then_saves(self):
        state = FakeState()
        msg = {"caption": "save this file", "document": {"file_id": "f3", "file_name": "x.zip", "mime_type": "application/zip"}}
        m = self._run(msg, state)
        m["attach"].assert_not_called()
        buttons = m["send"].call_args.args[2]
        self.assertEqual(buttons[0][0][1], "up:0")
        self.assertEqual(buttons[-1][0][1], "up:new")
        patches = self._patches(state)
        mocks = [p.start() for p in patches]
        try:
            telegram.do_choose_upload(111, "1", state)
        finally:
            for p in patches:
                p.stop()
        self.assertEqual(mocks[4].call_args.args[0], "mba")

    def test_unreadable_file_without_caption_asks_where(self):
        m = self._run({"document": {"file_id": "f4", "file_name": "deck.pptx", "mime_type": "application/zip"}}, FakeState())
        self.assertIn("Where should I save", m["send"].call_args.args[1])

    def test_too_big_files_are_explained(self):
        msg = {"caption": "upload this video to Dune", "video": {"file_id": "v", "file_size": 50 * 1024 * 1024}}
        m = self._run(msg, FakeState())
        m["upload"].assert_not_called()
        self.assertIn("over 20 MB", m["send"].call_args.args[1])


class NotionUploadTests(unittest.TestCase):
    def test_uploads_then_sends_multipart(self):
        created = mock.Mock(ok=True, **{"json.return_value": {"id": "u1"}})
        sent = mock.Mock(ok=True)
        with mock.patch.object(notion.requests, "request", return_value=created) as req, \
             mock.patch.object(notion.requests, "post", return_value=sent) as post:
            self.assertEqual(notion.upload_file(b"data", "a.pdf", "application/pdf"), "u1")
        self.assertEqual(req.call_args.kwargs["json"], {"filename": "a.pdf", "content_type": "application/pdf"})
        self.assertNotIn("Content-Type", post.call_args.kwargs["headers"])
        self.assertIn("file", post.call_args.kwargs["files"])

    def test_block_type_follows_the_file(self):
        with mock.patch.object(notion, "_append_blocks") as append:
            notion.attach_file("p", "u1", "application/pdf", caption="box office")
            notion.attach_file("p", "u2", "application/zip", name="deck.zip")
        self.assertEqual(append.call_args_list[0].args[1][0]["type"], "pdf")
        block = append.call_args_list[1].args[1][0]
        self.assertEqual(block["type"], "file")
        self.assertEqual(block["file"]["file_upload"]["id"], "u2")


if __name__ == "__main__":
    unittest.main()


class PublishAndPasteFixTests(unittest.TestCase):
    def test_expired_github_key_is_explained_with_retry(self):
        update = {"callback_query": {"data": "go:abc"}}
        text, buttons = telegram.failure_message(update, RuntimeError('GitHub 401: {"message": "Bad credentials"}'))
        self.assertIn("GITHUB_TOKEN", text)
        self.assertNotIn("Bad credentials", text)
        self.assertEqual(buttons, [[("🔁 Try again", "go:abc")]])

    def test_empty_paste_mode_gets_out_of_the_way(self):
        state = FakeState(awaitingNotes=0)
        msg = {"chat": {"id": 111}, "document": {"file_id": "z", "file_name": "deck.pptx", "mime_type": "application/zip"}}
        with mock.patch.object(telegram, "send") as send, \
             mock.patch.object(telegram, "file_targets", return_value=[]):
            telegram.handle_message(msg, state, Deadline(200))
        self.assertIsNone(state.get("awaitingNotes"))
        self.assertIn("Where should I save", send.call_args.args[1])

    def test_voice_note_during_paste_is_saved_as_notes(self):
        state = FakeState(awaitingNotes=1)
        saved = []
        with mock.patch.object(telegram, "send"), \
             mock.patch.object(telegram, "download_file", return_value=(b"ogg", "audio/ogg")), \
             mock.patch.object(telegram.gemini, "generate", return_value={"text": "Dune lost me"}), \
             mock.patch.object(telegram.session, "add", side_effect=lambda s, lines: saved.extend(lines)):
            telegram.handle_message({"chat": {"id": 111}, "voice": {"file_id": "v"}}, state, Deadline(200))
        self.assertEqual(saved, [("Amr (pasted notes)", "Dune lost me")])

    def test_photo_search_tries_shorter_phrases(self):
        from lib import photos
        self.assertEqual(photos._variants(["cinema audience watching a big screen"]),
                         ["cinema audience watching a big screen", "cinema audience", "big screen"])


class GitHubKeyChoiceTests(unittest.TestCase):
    def test_uses_the_key_that_can_write(self):
        from lib import github
        github._chosen.clear()
        def fake_get(url, timeout, headers):
            can = headers["Authorization"] == "Bearer good"
            return mock.Mock(ok=True, **{"json.return_value": {"permissions": {"push": can}}})
        with mock.patch.object(github.config, "GITHUB_TOKENS", ["weak", "good"]), \
             mock.patch.object(github.requests, "get", side_effect=fake_get):
            self.assertEqual(github._headers()["Authorization"], "Bearer good")
        github._chosen.clear()


class PublishImageTests(unittest.TestCase):
    def test_outside_images_are_copied_and_dead_ones_left_out(self):
        from lib import writer
        seen = {}
        def fake_read(page_id, handler):
            seen["ok"] = handler("https://images.example.com/a.jpg", "live one", False)
            seen["dead"] = handler("https://expired.example.com/b.png?lease=x", "dead one", False)
            return "body"
        downloads = {"https://images.example.com/a.jpg": (b"jpgdata", "jpg")}
        with mock.patch.object(writer.notion, "read_page_markdown", side_effect=fake_read), \
             mock.patch.object(writer, "_download_image", side_effect=lambda u: downloads.get(u)), \
             mock.patch.object(writer.content, "validate_for_publish", return_value=["stop here"]):
            props = {"id": "p", "title": "T", "slug": "t", "meta": {}, "tags": [], "cluster": "",
                     "contentType": "", "cover": None, "description": "d", "primaryKeyword": ""}
            with mock.patch.object(writer.notion, "page_props", return_value=props), \
                 mock.patch.object(writer.notion, "get_page", return_value={}), \
                 mock.patch.object(writer, "_resolve_slug", return_value=("t", None)):
                writer.publish("p")
        self.assertTrue(seen["ok"].startswith("/blog-media/t/"))
        self.assertIsNone(seen["dead"])
