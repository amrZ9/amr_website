"""Interviews are saved in Notion before any AI call and are never deleted."""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("TELEGRAM_BOT_TOKEN", "123:abc")
os.environ.setdefault("TELEGRAM_WEBHOOK_SECRET", "test-secret")
os.environ.setdefault("TELEGRAM_ALLOWED_CHAT_ID", "111")

from api import telegram  # noqa: E402
from lib import prompts, session  # noqa: E402
from lib.tg import Deadline  # noqa: E402


class FakeState:
    def __init__(self, **data):
        self.data = dict(data)

    def get(self, k, d=None):
        return self.data.get(k, d)

    def set(self, k, v):
        self.data[k] = v

    def save(self):
        pass


class SessionTests(unittest.TestCase):
    def test_first_message_creates_an_idea_row(self):
        state = FakeState()
        with mock.patch.object(session.notion, "create_page", return_value={"id": "p1"}) as create:
            session.add(state, [("Amr", "Dune vs Doomsday is a hype war, not a quality war")])
        args, kwargs = create.call_args
        self.assertEqual(args[2], "Idea")
        self.assertIn("Dune vs Doomsday", args[0])
        self.assertEqual(state.get("session"), "p1")

    def test_message_is_saved_even_when_the_model_fails(self):
        state = FakeState(session="p1")
        with mock.patch.object(telegram.session.notion, "read_page_markdown", return_value="**Mr. Blog:** hi"), \
             mock.patch.object(telegram.session.notion, "append_lines") as append, \
             mock.patch.object(telegram, "typing"), \
             mock.patch.object(telegram.writer, "interview_turn", side_effect=RuntimeError("503 high demand")):
            with self.assertRaises(RuntimeError):
                telegram.do_interview(1, "my long take", None, state, Deadline(200))
        append.assert_called_once_with("p1", [("Amr", "my long take")])

    def test_new_topic_keeps_the_page(self):
        state = FakeState(session="p1", ideaId="p1")
        page = {"id": "p1", "url": "https://notion/p1", "properties": {"Slug": {"rich_text": []}}}
        with mock.patch.object(session.notion, "get_page", return_value=page), \
             mock.patch.object(session.notion, "update_props") as update, \
             mock.patch.object(session.notion, "archive_page") as trash:
            url = session.detach(state)
        self.assertEqual(url, "https://notion/p1")
        trash.assert_not_called()
        update.assert_not_called()
        self.assertIsNone(state.get("session"))

    def test_legacy_hidden_session_becomes_a_visible_idea(self):
        state = FakeState(session="old")
        page = {"id": "old", "url": "u", "properties": {"Slug": {"rich_text": [{"plain_text": "_active_interview_session"}]}}}
        with mock.patch.object(session.notion, "get_page", return_value=page), \
             mock.patch.object(session.notion, "update_props") as update:
            session.detach(state)
        self.assertEqual(update.call_args.kwargs["status"], "Idea")
        self.assertEqual(update.call_args.kwargs["slug"], "")


class InterviewPromptTests(unittest.TestCase):
    def test_modes(self):
        open_p = prompts.interview_prompt("", "", [], 0)
        self.assertIn("Open the interview", open_p)
        reply_p = prompts.interview_prompt("**Mr. Blog:** q\n\n**Amr:** my answer", "", [], 1)
        self.assertIn("Reply now to Amr's latest message", reply_p)
        resume_p = prompts.interview_prompt("**Amr:** a\n\n**Mr. Blog:** q", "", [], 1)
        self.assertIn("back to continue", resume_p)

    def test_interviewer_asks_one_question_and_avoids_flattery(self):
        self.assertIn("exactly ONE question", prompts.INTERVIEWER_SYSTEM)
        self.assertIn("Never open with praise", prompts.INTERVIEWER_SYSTEM)


class FailureMessageTests(unittest.TestCase):
    def test_overload_is_explained_and_retryable(self):
        text, buttons = telegram.failure_message({"message": {"text": "my take"}},
                                                 RuntimeError("gemini → 503: high demand"))
        self.assertIn("overloaded", text)
        self.assertIn("saved in Notion", text)
        self.assertEqual(buttons[0][0][1], "retry")
        text, buttons = telegram.failure_message({"callback_query": {"data": "draft_now"}}, RuntimeError("x"))
        self.assertEqual(buttons[0][0][1], "draft_now")

    def test_a_command_cancels_a_pending_idea(self):
        state = FakeState(awaitingIdea=True)
        with mock.patch.object(telegram, "do_list_ideas") as list_ideas:
            telegram.handle_message({"chat": {"id": 1}, "text": "/ideas"}, state, Deadline(200))
        list_ideas.assert_called_once()
        self.assertNotIn("awaitingIdea", state.data)


if __name__ == "__main__":
    unittest.main()


class AttachmentTests(unittest.TestCase):
    def test_photo_with_caption_is_shown_to_mr_blog_and_saved(self):
        state = FakeState()
        msg = {"chat": {"id": 111}, "caption": "what do you think of this",
               "photo": [{"file_id": "small"}, {"file_id": "big"}]}
        saved = []
        with mock.patch.object(telegram, "typing"), \
             mock.patch.object(telegram, "send") as send, \
             mock.patch.object(telegram.session, "current", return_value=("p1", "")), \
             mock.patch.object(telegram.session, "add", side_effect=lambda s, lines: saved.extend(lines)), \
             mock.patch.object(telegram, "download_file", return_value=(b"img", "image/jpeg")) as dl, \
             mock.patch.object(telegram.writer, "interview_turn", return_value=("", "Sharp chart.")) as turn:
            telegram.handle_message(msg, state, Deadline(200))
        dl.assert_called_once_with("big")
        self.assertEqual(turn.call_args.kwargs["attachment"], (b"img", "image/jpeg"))
        self.assertEqual(saved[0], ("Amr", "[shared an image] what do you think of this"))
        self.assertEqual(saved[1], ("Mr. Blog", "Sharp chart."))
        self.assertIn("Sharp chart.", send.call_args.args[1])

    def test_unsupported_file_gets_a_clear_answer(self):
        msg = {"chat": {"id": 111}, "document": {"file_id": "z", "mime_type": "application/zip"}}
        with mock.patch.object(telegram, "send") as send:
            telegram.handle_message(msg, FakeState(), Deadline(200))
        self.assertIn("photos, screenshots and PDFs", send.call_args.args[1])

    def test_failed_caption_message_offers_retry(self):
        update = {"message": {"chat": {"id": 111}, "caption": "what do you think", "photo": [{"file_id": "x"}]}}
        text, buttons = telegram.failure_message(update, RuntimeError("429"))
        self.assertIn("saved in Notion", text)
        self.assertTrue(buttons)


class RewriteAndLongerTests(unittest.TestCase):
    def test_draft_buttons_offer_rewrite_and_longer(self):
        flat = [data for row in telegram.draft_buttons("p" * 36) for _, data in row]
        self.assertIn("rw:" + "p" * 36, flat)
        self.assertIn("long:" + "p" * 36, flat)
        self.assertTrue(all(len(d.encode()) <= 64 for d in flat))

    def test_rewrite_starts_again_from_the_interview(self):
        from lib import writer
        props = {"meta": {"interviewId": "iv1"}}
        draft = {"title": "T", "slug": "t", "bodyMarkdown": "x"}
        with mock.patch.object(writer.notion, "get_page", return_value={}), \
             mock.patch.object(writer.notion, "page_props", return_value=props), \
             mock.patch.object(writer.notion, "read_page_markdown", return_value="**Amr:** Dune vs Doomsday") as read, \
             mock.patch.object(writer, "run_draft_pipeline", return_value=draft) as pipe, \
             mock.patch.object(writer, "save_draft_to_notion", return_value={"id": "new"}) as save, \
             mock.patch.object(writer.notion, "archive_page") as archive:
            result = writer.rewrite_draft("old", Deadline(280), lambda m: None)
        read.assert_called_once_with("iv1")
        self.assertIn("Dune vs Doomsday", pipe.call_args.args[0])
        self.assertEqual(save.call_args.kwargs["interview_id"], "iv1")
        archive.assert_called_once_with("old")
        self.assertEqual(result["mode"], "pipeline")

    def test_rewrite_without_interview_rewrites_the_draft(self):
        from lib import writer
        with mock.patch.object(writer.notion, "get_page", return_value={}), \
             mock.patch.object(writer.notion, "page_props", return_value={"meta": {}}), \
             mock.patch.object(writer, "revise_draft", return_value={"page": {"id": "n"}}) as revise:
            result = writer.rewrite_draft("old", Deadline(280), lambda m: None)
        self.assertEqual(revise.call_args.args[1], prompts.FULL_REWRITE_REQUEST)
        self.assertEqual(result["mode"], "revise")

    def test_longer_button_asks_for_a_longer_version(self):
        result = {"page": {"id": "n", "url": "u"}, "title": "T", "body": "word " * 2500,
                  "summary": "Expanded.", "meta": {}}
        with mock.patch.object(telegram.writer, "revise_draft", return_value=result) as revise, \
             mock.patch.object(telegram, "send") as send:
            telegram.do_longer(111, "old", FakeState(), Deadline(280))
        self.assertEqual(revise.call_args.args[1], prompts.LONGER_REQUEST)
        self.assertIn("2500 words", send.call_args.args[1])
