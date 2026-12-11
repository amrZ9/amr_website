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


class HashtagTests(unittest.TestCase):
    def test_trending_hashtags_go_on_x_and_linkedin(self):
        from lib import writer
        kit = {"linkedin": "Marvel has an army.\nFull post: [LINK]",
               "xThread": ["Marvel has an army. Dune has an audience.", "Proof.", "Read it: [LINK]"],
               "share": "New post [LINK]"}
        found = {"text": '{"x": ["#Dunesday", "AvengersDoomsday"], "linkedin": ["#Dunesday", "#DunePartThree", "#Marvel", "#Cinema"]}'}
        with mock.patch.object(writer.llm, "generate_json", return_value=kit), \
             mock.patch.object(writer.gemini, "generate", return_value=found) as search:
            out = writer.distribution_kit("T", "d", "body", "https://x.y/p", Deadline(200), tags=["Marvel"])
        self.assertTrue(search.call_args.kwargs["search"])
        self.assertTrue(out["xThread"][0].endswith("#Dunesday #AvengersDoomsday"))
        self.assertTrue(out["linkedin"].endswith("#Dunesday #DunePartThree #Marvel #Cinema"))
        self.assertNotIn("#", out["xThread"][1])

    def test_falls_back_to_post_tags_when_search_fails(self):
        from lib import writer
        kit = {"linkedin": "Post [LINK]", "xThread": ["One"], "share": "s"}
        with mock.patch.object(writer.llm, "generate_json", return_value=kit), \
             mock.patch.object(writer.gemini, "generate", side_effect=writer.gemini.GeminiError("down")):
            out = writer.distribution_kit("T", "d", "b", "https://x.y/p", Deadline(200), tags=["Box Office", "Dune"])
        self.assertIn("#BoxOffice #Dune", out["linkedin"])


class BrokenPhotoTests(unittest.TestCase):
    def test_broken_photos_stop_publishing_and_files_swap_in(self):
        from lib import writer
        images = [{"id": "b1", "url": "https://x.instinctusercontent.com/a.png?lease=old", "hosted": False, "caption": "Cinema"},
                  {"id": "b2", "url": "https://www.amrz9.com/blog-media/p/ok.webp", "hosted": False, "caption": "Fine"},
                  {"id": "b3", "url": "https://s3.notion/x", "hosted": True, "caption": "Uploaded"},
                  {"id": "b4", "url": "https://x.instinctusercontent.com/b.jpg?lease=old", "hosted": False, "caption": "Poster"}]
        with mock.patch.object(writer.notion, "image_blocks", return_value=images), \
             mock.patch.object(writer, "_image_works", return_value=False) as check:
            broken = writer.broken_images("page")
        self.assertEqual([b["id"] for b in broken], ["b1", "b4"])
        self.assertEqual(check.call_count, 2)

        state = FakeState()
        with mock.patch.object(telegram.writer, "broken_images", return_value=broken), \
             mock.patch.object(telegram.writer, "publish") as publish, \
             mock.patch.object(telegram, "send") as send:
            telegram.do_publish(111, "page", Deadline(200), state)
        publish.assert_not_called()
        self.assertIn("2 photo(s)", send.call_args.args[1])
        self.assertEqual(send.call_args.args[2][0][0][1], "pubf:page")

        with mock.patch.object(telegram, "typing"), \
             mock.patch.object(telegram, "download_file", return_value=(b"img", "image/jpeg")), \
             mock.patch.object(telegram.notion, "upload_file", return_value="u1"), \
             mock.patch.object(telegram.notion, "replace_image") as replace, \
             mock.patch.object(telegram, "send") as send:
            telegram.handle_message({"chat": {"id": 111}, "photo": [{"file_id": "p1"}]}, state, Deadline(200))
            replace.assert_called_with("page", "b1", "u1", "Cinema")
            self.assertIn("Poster", send.call_args.args[1])
            telegram.handle_message({"chat": {"id": 111}, "photo": [{"file_id": "p2"}]}, state, Deadline(200))
            replace.assert_called_with("page", "b4", "u1", "Poster")
            self.assertEqual(send.call_args.args[2][0][0][1], "publish:page")
        self.assertIsNone(state.get("pendingImages"))

    def test_replace_image_puts_it_in_the_same_spot(self):
        with mock.patch.object(notion, "_request") as req:
            notion.replace_image("page", "old", "u1", "Cinema")
        add, delete = req.call_args_list
        self.assertEqual(add.kwargs["json"]["after"], "old")
        self.assertEqual(add.kwargs["json"]["children"][0]["image"]["file_upload"]["id"], "u1")
        self.assertEqual(delete.args, ("DELETE", "/blocks/old"))


class PostLayoutOptionTests(unittest.TestCase):
    def test_quote_attribution_stays_in_the_quote(self):
        block = {"type": "quote", "has_children": False,
                 "quote": {"rich_text": [{"type": "text", "plain_text": '"Hello."\n\n— Someone', "text": {"content": '"Hello."\n\n— Someone'}, "annotations": {}}]}}
        self.assertEqual(notion.blocks_to_markdown([block]), '> "Hello."\n>\n> — Someone')

    def test_hidden_description_survives_republishing(self):
        from lib import content
        post = content.build_post_file("T", {"description": "d", "showDescription": False}, "body", notion_id="n")
        self.assertIn("showDescription: false", post)
        self.assertNotIn("showDescription", content.build_post_file("T", {"description": "d"}, "body", notion_id="n"))


class DraftPreviewTests(unittest.TestCase):
    def test_preview_link_has_a_key_only_the_bot_can_make(self):
        from lib import writer
        url = writer.preview_url("431978ab-b797-8159-86a0-f2eaa98c58c6")
        self.assertIn("/blog/preview/?id=431978abb797815986a0f2eaa98c58c6&key=", url)
        self.assertEqual(writer.preview_key("431978ab-b797-8159-86a0-f2eaa98c58c6"),
                         writer.preview_key("431978abb797815986a0f2eaa98c58c6"))
        self.assertNotEqual(writer.preview_key("a" * 32), writer.preview_key("b" * 32))

    def test_preview_file_is_the_post_file_from_notion(self):
        from lib import writer
        props = {"id": "p", "title": "Dune", "slug": "dune", "meta": {"description": "d"}, "tags": ["Film"],
                 "cluster": "", "contentType": "", "cover": None, "description": "", "primaryKeyword": ""}
        with mock.patch.object(writer.notion, "get_page", return_value={}), \
             mock.patch.object(writer.notion, "page_props", return_value=props), \
             mock.patch.object(writer.notion, "read_page_markdown", return_value="## Hello\n\nBody"):
            text = writer.preview_file("p")
        self.assertTrue(text.startswith("---\ntitle: \"Dune\""))
        self.assertIn("## Hello", text)

    def test_buttons_with_links_open_the_link(self):
        from lib import tg
        self.assertEqual(tg._button("👀 Preview", "https://www.amrz9.com/blog/preview/x?key=y"),
                         {"text": "👀 Preview", "url": "https://www.amrz9.com/blog/preview/x?key=y"})
        self.assertEqual(tg._button("🚀 Publish", "publish:p"), {"text": "🚀 Publish", "callback_data": "publish:p"})
        rows = telegram.draft_buttons("p")
        self.assertTrue(rows[0][0][1].startswith("https://"))
