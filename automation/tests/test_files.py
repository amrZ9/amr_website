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
        def fake_read(page_id, handler, alts=None):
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
             mock.patch.object(telegram.writer, "review_status", return_value={"ok": True}), \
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


class PublishSeoTests(unittest.TestCase):
    PROPS = {"id": "p", "title": "Marketing with AI", "slug": "", "cover": None, "contentType": "",
             "description": "Old bot description", "primaryKeyword": "old keyword", "tags": ["Marketing"],
             "cluster": "Growth & Marketing",
             "meta": {"description": "Old bot description", "primaryKeyword": "old keyword",
                      "tags": ["Marketing"], "cluster": "Growth & Marketing"}}
    BODY = "Intro about ai in marketing.\n\n## One\n\nText.\n\n![](https://x/a.png)"

    def test_fingerprint_ignores_photo_links_but_not_words(self):
        from lib import writer
        a = writer.text_fingerprint("Hello world\n\n![](https://notion/one?sig=1)")
        self.assertEqual(a, writer.text_fingerprint("Hello  world\n\n![](https://notion/two?sig=2)"))
        self.assertNotEqual(a, writer.text_fingerprint("Hello there world"))

    def _run(self, props, answer):
        from lib import writer
        saved = {}
        with mock.patch.object(writer.notion, "get_page", return_value={}), \
             mock.patch.object(writer.notion, "page_props", return_value=props), \
             mock.patch.object(writer.notion, "read_page_markdown", return_value=self.BODY), \
             mock.patch.object(writer.notion, "published_taxonomy", return_value=(["Marketing", "AI"], ["Growth & Marketing"])), \
             mock.patch.object(writer, "research_keywords", return_value=["ai in marketing"]), \
             mock.patch.object(writer.llm, "generate_json", return_value=answer), \
             mock.patch.object(writer.notion, "update_props", side_effect=lambda pid, **kw: saved.update(kw)):
            result = writer.optimize_seo("p", writer.Deadline(300))
        return result, saved

    ANSWER = {"primaryKeyword": "AI in Marketing", "secondaryKeywords": ["ai marketing tools"],
              "description": "Why AI in marketing still needs a person who knows the business well enough to say not yet, with five steps.",
              "tags": ["Marketing", "AI"], "cluster": "Growth & Marketing", "contentType": "opinion",
              "searchIntent": "opinion", "socialPost": "Read it [LINK]", "tips": ["Put the keyword in a subheading"]}

    def test_seo_is_redone_for_amrs_own_text_and_remembered(self):
        result, saved = self._run(dict(self.PROPS, meta=dict(self.PROPS["meta"])), self.ANSWER)
        self.assertEqual(result["keyword"], "ai in marketing")
        self.assertEqual(saved["meta"]["description"], self.ANSWER["description"])
        self.assertEqual(saved["extra"]["Primary Keyword"], "ai in marketing")
        from lib import writer
        self.assertEqual(saved["meta"]["seoFor"], writer.text_fingerprint(self.BODY))
        self.assertEqual(result["tips"], ["Put the keyword in a subheading"])

    def test_what_amr_typed_in_notion_columns_wins(self):
        props = dict(self.PROPS, description="My own description, typed in Notion by hand.",
                     meta=dict(self.PROPS["meta"]))
        result, saved = self._run(props, self.ANSWER)
        self.assertEqual(saved["meta"]["description"], "My own description, typed in Notion by hand.")
        self.assertEqual(result["keyword"], "ai in marketing")  # untouched column: bot may update it

    def test_menu_is_short(self):
        from lib import setup
        self.assertLessEqual(len(setup.COMMANDS), 4)
        self.assertIn("drafts", [c["command"] for c in setup.COMMANDS])


class SeoLockTests(PublishSeoTests):
    def test_live_post_keeps_its_keyword_after_edits(self):
        meta = dict(self.PROPS["meta"], seoLocked=True, seoChosen=True)
        props = dict(self.PROPS, meta=meta)
        from lib import writer
        saved = {}
        with mock.patch.object(writer.notion, "get_page", return_value={}), \
             mock.patch.object(writer.notion, "page_props", return_value=props), \
             mock.patch.object(writer.notion, "read_page_markdown", return_value=self.BODY), \
             mock.patch.object(writer.llm, "generate_json") as ai, \
             mock.patch.object(writer.notion, "update_props", side_effect=lambda pid, **kw: saved.update(kw)):
            result = writer.optimize_seo("p", writer.Deadline(300))
        ai.assert_not_called()
        self.assertTrue(result["locked"])
        self.assertEqual(result["keyword"], "old keyword")
        self.assertNotIn("description", saved.get("extra", {}))
        self.assertTrue(any("first paragraph" in t for t in result["tips"]))

    def test_pick_new_seo_unlocks_on_request(self):
        meta = dict(self.PROPS["meta"], seoLocked=True, seoChosen=True)
        from lib import writer
        saved = {}
        with mock.patch.object(writer.notion, "get_page", return_value={}), \
             mock.patch.object(writer.notion, "page_props", return_value=dict(self.PROPS, meta=meta)), \
             mock.patch.object(writer.notion, "read_page_markdown", return_value=self.BODY), \
             mock.patch.object(writer.notion, "published_taxonomy", return_value=([], [])), \
             mock.patch.object(writer, "research_keywords", return_value=[]), \
             mock.patch.object(writer.llm, "generate_json", return_value=self.ANSWER), \
             mock.patch.object(writer.notion, "update_props", side_effect=lambda pid, **kw: saved.update(kw)):
            result = writer.optimize_seo("p", writer.Deadline(300), force=True)
        self.assertFalse(result["locked"])
        self.assertEqual(result["keyword"], "ai in marketing")

    def test_post_published_with_older_seo_gets_one_real_pass(self):
        # Live, but the SEO was picked for different text (no seoChosen): not locked yet.
        meta = dict(self.PROPS["meta"], seoLocked=True)
        result, _ = self._run(dict(self.PROPS, meta=meta), self.ANSWER)
        self.assertFalse(result["locked"])


def _blk(kind, text="", bid=None):
    return {"id": bid or text[:8] or kind, "type": kind, "has_children": False,
            kind: {"rich_text": [{"plain_text": text, "annotations": {}}] if text else []}}


class PastedDraftTests(unittest.TestCase):
    def test_idea_notes_are_found_but_the_post_is_not(self):
        from lib import notion
        page = [_blk("heading_2", "Working Angle"), _blk("paragraph", "The angle."),
                _blk("heading_2", "Raw note"), _blk("paragraph", "raw thought"),
                _blk("heading_2", "Questions to Explore with Mr. Blog"),
                _blk("bulleted_list_item", "q1"), _blk("bulleted_list_item", "q2"),
                _blk("paragraph", "My real opening paragraph."), _blk("heading_2", "My first section")]
        notes = notion.bot_note_blocks(page)
        self.assertEqual(len(notes), 7)
        self.assertNotIn("My real opening paragraph.", [notion._block_plain(b) for b in notes])

    def test_raw_note_never_swallows_the_opening(self):
        from lib import notion
        page = [_blk("heading_2", "Raw note"), _blk("paragraph", "raw thought"),
                _blk("paragraph", "My real opening."), _blk("heading_2", "Section")]
        texts = [notion._block_plain(b) for b in notion.bot_note_blocks(page)]
        self.assertEqual(texts, ["Raw note", "raw thought"])

    def test_interview_and_brief_are_notes(self):
        from lib import notion
        page = [_blk("heading_2", "Interview"), _blk("paragraph", "Amr: idea"), _blk("paragraph", "Mr. Blog: q?"),
                _blk("heading_2", "Brief"), _blk("paragraph", "The take: x"), _blk("bulleted_list_item", "best"),
                _blk("paragraph", "⚠️ Weak spot: y"), _blk("paragraph", "Opening of the post.")]
        texts = [notion._block_plain(b) for b in notion.bot_note_blocks(page)]
        self.assertNotIn("Opening of the post.", texts)
        self.assertIn("⚠️ Weak spot: y", texts)

    def test_a_normal_post_has_no_notes(self):
        from lib import notion
        self.assertEqual(notion.bot_note_blocks([_blk("paragraph", "Hello"), _blk("heading_2", "Interview")]), [])

    def test_notes_toggle_is_never_published(self):
        from lib import notion
        toggle = _blk("toggle", notion.NOTES_TOGGLE_TITLE)
        toggle["has_children"] = True
        with mock.patch.object(notion, "list_children", side_effect=AssertionError("should not read notes")):
            md = notion.blocks_to_markdown([toggle, _blk("paragraph", "Post text")])
        self.assertEqual(md, "Post text")

    def test_link_suggestions_never_change_words(self):
        from lib import writer
        body = "AI can help with every step. Coca-Cola made the same move twice."
        raw = {"links": [
            {"find": "Coca-Cola made the same move twice.", "replace": "Coca-Cola made [the same move](/blog/old) twice.", "title": "Old"},
            {"find": "AI can help with every step.", "replace": "AI can help with [nearly every](/blog/old) step.", "title": "Bad"},
            {"find": "AI can help with every step.", "replace": "AI can help with [every step](/blog/made-up).", "title": "Made up"},
        ]}
        with mock.patch.object(writer.github, "existing_posts", return_value=[{"url": "/blog/old", "title": "Old", "description": ""}]), \
             mock.patch.object(writer.llm, "generate_json", return_value=raw):
            links = writer.suggest_links_out("T", body, "new", writer.Deadline(200))
        self.assertEqual([l["title"] for l in links], ["Old"])

    def test_needs_prepare_only_for_text_not_yet_gone_over(self):
        from lib import writer
        body = "Some text"
        fp = writer.text_fingerprint(body)
        for meta, expected in (({}, True), ({"seoFor": fp}, False), ({"preparedFor": fp}, False),
                               ({"preparedFor": "old"}, True)):
            with mock.patch.object(writer.notion, "get_page", return_value={}), \
                 mock.patch.object(writer.notion, "page_props", return_value={"meta": meta}), \
                 mock.patch.object(writer.notion, "read_page_markdown", return_value=body):
                self.assertEqual(writer.needs_prepare("p"), expected, meta)

    def test_publish_is_gated_by_the_review(self):
        state = mock.Mock()
        failed = {"passed": False}
        with mock.patch.object(telegram.writer, "review_status", return_value={"ok": False, "stale": True}), \
             mock.patch.object(telegram, "do_review", return_value=failed) as rev, \
             mock.patch.object(telegram, "send"), \
             mock.patch.object(telegram.writer, "publish") as pub:
            telegram.do_publish(1, "p", telegram.Deadline(300), state)
        rev.assert_called_once()
        pub.assert_not_called()

    def test_unchanged_text_gets_the_same_review_without_a_new_one(self):
        state = mock.Mock()
        status = {"ok": False, "stale": False, "title": "T", "keyword": "k",
                  "review": {"must": [{"where": "x", "problem": "p", "fix": "f"}], "could": []}}
        with mock.patch.object(telegram.writer, "review_status", return_value=status), \
             mock.patch.object(telegram, "do_review") as rev, \
             mock.patch.object(telegram, "send") as sent, \
             mock.patch.object(telegram.writer, "publish") as pub:
            telegram.do_publish(1, "p", telegram.Deadline(300), state)
        rev.assert_not_called()
        pub.assert_not_called()
        self.assertTrue(any("Must fix" in str(c) for c in sent.call_args_list))

    def test_passed_review_publishes(self):
        state = mock.Mock()
        with mock.patch.object(telegram.writer, "review_status", return_value={"ok": True}), \
             mock.patch.object(telegram.writer, "missing_descriptions", return_value=[]), \
             mock.patch.object(telegram.writer, "broken_images", return_value=[]), \
             mock.patch.object(telegram, "send"), \
             mock.patch.object(telegram.writer, "publish", return_value={"ok": False, "problems": ["x"]}) as pub:
            telegram.do_publish(1, "p", telegram.Deadline(300), state)
        pub.assert_called_once()

    def test_publish_message_lists_drafts(self):
        state = mock.Mock()
        state.get.return_value = None
        msg = {"chat": {"id": 1}, "text": "hey mr blog lets publish this"}
        with mock.patch.object(telegram, "do_list_drafts") as lst:
            telegram.handle_message(msg, state, telegram.Deadline(300))
        lst.assert_called_once()


class ReviewTests(unittest.TestCase):
    BODY = ("Intro paragraph without the phrase.\n\n## One\n\nText.\n\n## Two\n\nText.\n\n## Three\n\n"
            + "word " * 800)

    def test_system_checks_point_at_the_text(self):
        from lib import writer
        must, could = writer.system_checks("A good title for the post", {"primaryKeyword": "ai in marketing"}, self.BODY)
        wheres = " ".join(m["where"] for m in must)
        self.assertIn("Opening paragraph: Intro paragraph without the phrase.", wheres)
        self.assertIn("Subheadings: One | Two | Three", wheres)
        self.assertTrue(all(m["fix"] for m in must))

    def test_fix_list_is_ready_to_paste(self):
        from lib import writer
        text = writer.fix_list_text("T", "ai in marketing", [{"where": "w", "problem": "p", "fix": "f"}], [])
        self.assertIn("keep everything else exactly", text)
        self.assertIn("Main search keyword", text)
        self.assertIn('1. Where: "w"', text)

    def _review(self, ai_answer, meta=None):
        from lib import writer
        saved = {}
        prep = {"id": "p", "title": "A good title for the post", "url": "u", "seo": {"keyword": "x", "locked": True},
                "facts": [], "links": [], "tucked": 0, "titleRemoved": False, "words": 800, "titleOptions": [], "checks": []}
        body = self.BODY.replace("Intro paragraph without the phrase.", "Intro about ai in marketing.").replace("## One", "## AI in marketing")
        props = {"id": "p", "title": prep["title"], "meta": dict(meta or {"primaryKeyword": "ai in marketing"}),
                 "primaryKeyword": "ai in marketing", "description": "", "tags": [], "cluster": "", "contentType": "", "slug": ""}
        with mock.patch.object(writer, "prepare_draft", return_value=prep), \
             mock.patch.object(writer.notion, "get_page", return_value={}), \
             mock.patch.object(writer.notion, "page_props", return_value=props), \
             mock.patch.object(writer.notion, "read_page_markdown", return_value=body), \
             mock.patch.object(writer.guide, "load", return_value=("guide", None)), \
             mock.patch.object(writer.llm, "generate_json", return_value=ai_answer), \
             mock.patch.object(writer.notion, "update_props", side_effect=lambda pid, **kw: saved.update(kw)):
            return writer.review_draft("p", writer.Deadline(300)), saved

    def test_clean_post_passes_and_is_remembered(self):
        result, saved = self._review({"must": [], "could": []})
        self.assertTrue(result["passed"])
        self.assertEqual(saved["meta"]["reviewPassedFor"], saved["meta"]["review"]["for"])

    def test_guide_breaks_block_publishing(self):
        result, saved = self._review({"must": [{"where": "In today's fast-paced world", "problem": "Banned phrase", "fix": "Cut it"}]})
        self.assertFalse(result["passed"])
        self.assertNotIn("reviewPassedFor", saved["meta"])
        self.assertIn("In today's fast-paced world", result["fixText"])

    def test_status_follows_the_text(self):
        from lib import writer
        fp = writer.text_fingerprint("text")
        cases = [({"reviewPassedFor": fp}, True, None), ({"reviewBypassedFor": fp}, True, None),
                 ({"seoFor": fp}, True, None), ({"review": {"for": fp, "must": [1]}}, False, False),
                 ({"review": {"for": "old", "must": [1]}}, False, True)]
        for meta, ok, stale in cases:
            with mock.patch.object(writer.notion, "get_page", return_value={}), \
                 mock.patch.object(writer.notion, "page_props", return_value={"meta": meta, "title": "T"}), \
                 mock.patch.object(writer.notion, "read_page_markdown", return_value="text"):
                st = writer.review_status("p")
            self.assertEqual(st["ok"], ok, meta)
            if stale is not None:
                self.assertEqual(st["stale"], stale, meta)


class PhotoTests(unittest.TestCase):
    def _photo(self, size, fmt="PNG"):
        from io import BytesIO
        from PIL import Image
        img = Image.new("RGB", size)
        for x in range(0, size[0], 7):  # some detail so it isn't trivially small
            for y in range(0, size[1], 11):
                img.putpixel((x, y), (x % 255, y % 255, (x * y) % 255))
        out = BytesIO()
        img.save(out, fmt)
        return out.getvalue()

    def test_big_photos_are_shrunk_to_webp(self):
        from io import BytesIO
        from PIL import Image
        from lib import writer
        data, ext = writer.optimize_image(self._photo((3000, 1700)), "png")
        self.assertEqual(ext, "webp")
        w, h = Image.open(BytesIO(data)).size
        self.assertTrue(w <= 1520 and h <= 855 and (w == 1520 or h == 855))

    def test_gifs_and_broken_files_are_left_alone(self):
        from lib import writer
        self.assertEqual(writer.optimize_image(b"GIF89a...", "gif"), (b"GIF89a...", "gif"))
        self.assertEqual(writer.optimize_image(b"not an image", "jpg"), (b"not an image", "jpg"))

    def test_amrs_description_goes_with_the_photo_and_caption_still_shows(self):
        from lib import notion
        block = {"id": "img1", "type": "image", "has_children": False,
                 "image": {"type": "external", "external": {"url": "https://x/a.jpg"},
                           "caption": [{"plain_text": "Credit: Disney", "annotations": {}}]}}
        md = notion.blocks_to_markdown([block], lambda u, c, h: "/blog-media/p/a.webp", alts={"img1": "My words"})
        self.assertEqual(md, '![My words](/blog-media/p/a.webp "Credit: Disney")')
        plain = notion.blocks_to_markdown([block], lambda u, c, h: "/blog-media/p/a.webp")
        self.assertEqual(plain, "![Credit: Disney](/blog-media/p/a.webp)")

    def test_only_uncaptioned_undescribed_photos_are_asked_about(self):
        from lib import writer
        imgs = [{"id": "a", "caption": "Poster: Marvel", "url": "u", "hosted": False},
                {"id": "b", "caption": "", "url": "u", "hosted": False},
                {"id": "c", "caption": "", "url": "u", "hosted": False},
                {"id": "d", "caption": "", "url": "u", "hosted": False}]
        meta = {"imageAlts": {"c": "described"}, "altSkipped": ["d"]}
        with mock.patch.object(writer.notion, "get_page", return_value={}), \
             mock.patch.object(writer.notion, "page_props", return_value={"meta": meta}), \
             mock.patch.object(writer.notion, "image_blocks", return_value=imgs):
            self.assertEqual([m["id"] for m in writer.missing_descriptions("p")], ["b"])

    def test_publish_asks_then_continues_after_the_last_answer(self):
        state = FakeState()
        missing = [{"id": "b", "caption": "", "url": "https://x/b.jpg", "hosted": True}]
        with mock.patch.object(telegram.writer, "review_status", return_value={"ok": True}), \
             mock.patch.object(telegram.writer, "broken_images", return_value=[]), \
             mock.patch.object(telegram.writer, "missing_descriptions", return_value=missing), \
             mock.patch.object(telegram.notion, "image_blocks", return_value=missing), \
             mock.patch.object(telegram, "send_photo", return_value=True), \
             mock.patch.object(telegram, "send"), \
             mock.patch.object(telegram.writer, "publish") as pub:
            telegram.do_publish(1, "p", telegram.Deadline(300), state)
        pub.assert_not_called()
        self.assertEqual(state.get("awaitingAlts")["ids"], ["b"])
        with mock.patch.object(telegram.writer, "save_description") as save, \
             mock.patch.object(telegram, "send"), \
             mock.patch.object(telegram, "do_publish") as again:
            telegram.handle_message({"chat": {"id": 1}, "text": "Our team's first moodboard, made with AI"},
                                    state, telegram.Deadline(300))
        save.assert_called_once_with("p", "b", "Our team's first moodboard, made with AI")
        again.assert_called_once()


class ReviewFairnessTests(unittest.TestCase):
    def test_possessive_and_curly_quote_still_count_as_the_keyword(self):
        from lib import content
        self.assertTrue(content.has_keyword("sylvester stallone career",
                                            "for me, Sylvester Stallone’s career has been exactly that"))
        self.assertTrue(content.has_keyword("sylvester stallone career", "Where Sylvester Stallone's Career Began"))
        self.assertFalse(content.has_keyword("stallone career", "Stallone’s careers in film"))

    def test_reviewer_sees_photos_as_short_notes_so_the_end_is_not_cut(self):
        from lib import content
        long_url = "https://prod-files-secure.s3.amazonaws.com/x/" + "a" * 1500
        text = content.review_text(f"Intro.\n\n![Rocky vs. Dwight]({long_url})\n\nThe ending.")
        self.assertEqual(text, "Intro.\n\n[photo: Rocky vs. Dwight]\n\nThe ending.")


class PhotoCapTests(unittest.TestCase):
    def test_more_than_five_photos_must_be_cut(self):
        from lib import writer
        body = "Intro words here.\n\n" + "\n\n".join(f"![p{i}](/x/{i}.webp)" for i in range(6))
        must, _ = writer.system_checks("A fine title for this post", {}, body)
        self.assertTrue(any(m["where"] == "Photos" for m in must))
        must, _ = writer.system_checks("A fine title for this post", {}, body.rsplit("\n\n", 1)[0])
        self.assertFalse(any(m["where"] == "Photos" for m in must))


class NotionLinkTests(unittest.TestCase):
    def test_site_links_typed_in_notion_point_at_the_website(self):
        from lib import notion
        self.assertEqual(notion._site_relative("https://app.notion.com/about"), "/about")
        self.assertEqual(notion._site_relative("https://www.notion.so/blog/why-batman-never-flies#jarvis"),
                         "/blog/why-batman-never-flies#jarvis")
        page = "https://www.notion.so/My-page-42f978abb79781639358f944af6e67a4"
        self.assertEqual(notion._site_relative(page), page)


class CaptionTests(unittest.TestCase):
    def test_bold_captions_come_out_as_plain_words(self):
        from lib import notion
        block = {"id": "i", "type": "image", "has_children": False,
                 "image": {"type": "external", "external": {"url": "https://x/a.jpg"},
                           "caption": [{"plain_text": " Rocky vs. Dwight", "annotations": {"bold": True}},
                                       {"plain_text": ".", "annotations": {}}]}}
        md = notion.blocks_to_markdown([block], lambda u, c, h: "/blog-media/p/a.webp")
        self.assertEqual(md, "![Rocky vs. Dwight.](/blog-media/p/a.webp)")



class DraftsListTests(unittest.TestCase):
    def test_drafts_list_never_shows_published_posts(self):
        draft = {"id": "d", "title": "New one", "slug": "", "status": "Draft", "meta": {}}
        with mock.patch.object(telegram.notion, "recent_drafts", return_value=[{"id": "d"}]), \
             mock.patch.object(telegram.notion, "recently_published") as published, \
             mock.patch.object(telegram.notion, "page_props", return_value=draft), \
             mock.patch.object(telegram.writer, "review_status", return_value={"ok": False, "stale": True}):
            self.assertEqual([i["id"] for i in telegram.waiting_posts(FakeState())], ["d"])
        published.assert_not_called()
