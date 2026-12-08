"""The writing guide, the brief step and learning from Amr's edits."""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("TELEGRAM_BOT_TOKEN", "123:abc")
os.environ.setdefault("TELEGRAM_WEBHOOK_SECRET", "test-secret")
os.environ.setdefault("TELEGRAM_ALLOWED_CHAT_ID", "111")

from api import telegram  # noqa: E402
from lib import guide, prompts, writer  # noqa: E402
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


class GuideTests(unittest.TestCase):
    def test_banned_phrases_come_from_the_guide(self):
        phrases = guide.banned_phrases(guide.DEFAULT_GUIDE)
        self.assertIn("reactive engine", phrases)
        hits = guide.banned_hits("Dune needs a reactive engine, ultimately.", guide.DEFAULT_GUIDE)
        self.assertEqual(set(hits), {"reactive engine", "ultimately"})

    def test_learnings_land_in_the_right_sections(self):
        saved = {}
        with mock.patch.object(guide, "_CACHE", (10**12, guide.DEFAULT_GUIDE, "g1")), \
             mock.patch.object(guide.time, "monotonic", return_value=10**12), \
             mock.patch.object(guide.notion, "replace_page_body", side_effect=lambda pid, blocks: saved.update(pid=pid)), \
             mock.patch.object(guide.notion, "markdown_to_blocks", side_effect=lambda md: saved.update(md=md) or []):
            changed = guide.add_learnings(["Opens with a confession, not context."], ["a tale as old as time"])
        self.assertTrue(changed)
        md = saved["md"]
        self.assertIn('"a tale as old as time"', guide.section(md, guide.BAN_HEADING))
        self.assertIn("Opens with a confession", guide.section(md, guide.LEARNED_HEADING))
        self.assertNotIn("Mr. Blog adds notes here", md)

    def test_failed_checks_flag_banned_phrases_and_takeaways(self):
        draft = {"title": "Dune lost me", "slug": "dune", "description": "x", "primaryKeyword": "dune",
                 "bodyMarkdown": "Ultimately it matters.\n\n## Key takeaways\n- a"}
        with mock.patch.object(writer.content, "seo_report", return_value=[]):
            failed = writer._failed_checks(draft, guide.DEFAULT_GUIDE)
        self.assertTrue(any("ultimately" in f for f in failed))
        self.assertTrue(any("Key takeaways" in f for f in failed))


class BriefTests(unittest.TestCase):
    def test_last_section_takes_the_newest_brief(self):
        md = "## Interview\n**Amr:** hi\n## Brief\nold\n## Research notes\nfacts\n## Brief\nnew take"
        self.assertEqual(writer.last_section(md, writer.BRIEF_HEADING), "new take")
        self.assertEqual(writer.last_section(md, writer.RESEARCH_HEADING), "facts")

    def test_draft_button_sends_a_brief_first(self):
        brief = {"take": "Dune lost me without a fight", "whyNow": "Both open Dec 18", "titles": ["I forgot Dune existed"],
                 "missing": "No prediction yet: who wins the weekend?"}
        with mock.patch.object(telegram.session, "current", return_value=("p1", "**Amr:** Dune vs Doomsday")), \
             mock.patch.object(telegram.writer, "make_brief", return_value={"brief": brief, "research": "box office notes"}), \
             mock.patch.object(telegram.notion, "append_markdown") as append, \
             mock.patch.object(telegram, "send") as send, \
             mock.patch.object(telegram.writer, "run_draft_pipeline") as pipeline:
            telegram.do_draft(111, FakeState(), Deadline(280))
        pipeline.assert_not_called()
        saved = append.call_args.args[1]
        self.assertIn("## Brief", saved)
        self.assertIn("## Research notes", saved)
        text, buttons = send.call_args.args[1], send.call_args.args[2]
        self.assertIn("Dune lost me without a fight", text)
        self.assertIn("Weak spot", text)
        self.assertEqual(buttons, telegram.BRIEF_BUTTONS)

    def test_brief_note_updates_brief_without_new_research(self):
        state = FakeState(awaitingBrief=True)
        material = "**Amr:** x\n## Research notes\nfacts"
        with mock.patch.object(telegram.session, "current", return_value=("p1", material)), \
             mock.patch.object(telegram.session, "add") as add, \
             mock.patch.object(telegram.writer, "make_brief", return_value={"brief": {"take": "t"}, "research": "facts"}) as mk, \
             mock.patch.object(telegram.notion, "append_markdown") as append, \
             mock.patch.object(telegram, "send"):
            telegram.handle_message({"chat": {"id": 111}, "text": "my prediction: Doomsday wins"}, state, Deadline(280))
        add.assert_called_once_with(state, [("Amr (brief note)", "my prediction: Doomsday wins")])
        self.assertEqual(mk.call_args.kwargs["research"], "facts")
        self.assertNotIn("## Research notes", append.call_args.args[1])
        self.assertIsNone(state.get("awaitingBrief"))

    def test_writer_gets_guide_and_brief(self):
        prompt = prompts.writer_prompt("material", "research", [], [], guide="GUIDE TEXT", brief="BRIEF TEXT")
        self.assertIn("GUIDE TEXT", prompt)
        self.assertIn("BRIEF TEXT", prompt)


class LearningTests(unittest.TestCase):
    def test_learns_from_edits_once(self):
        page = {"id": "post1"}
        props = {"title": "Dune lost me", "meta": {"originalId": "orig1"}}
        bodies = {"orig1": "Ultimately the hype machine wins the weekend " * 20,
                  "post1": "I forgot Dune existed. That's the whole story " * 20}
        with mock.patch.object(writer.notion, "recently_published", return_value=[page]), \
             mock.patch.object(writer.notion, "page_props", return_value=props), \
             mock.patch.object(writer.notion, "read_page_markdown", side_effect=lambda pid: bodies[pid]), \
             mock.patch.object(writer.llm, "generate_json", return_value={"voice": ["Open with the confession."], "banned": ["hype machine"]}), \
             mock.patch.object(writer.guide, "add_learnings") as add, \
             mock.patch.object(writer.notion, "update_props") as update:
            lessons = writer.learn_from_published(Deadline(280))
        add.assert_called_once_with(["Open with the confession."], ["hype machine"])
        self.assertTrue(update.call_args.kwargs["meta"]["learned"])
        self.assertEqual(lessons[0]["title"], "Dune lost me")

    def test_skips_posts_already_learned(self):
        with mock.patch.object(writer.notion, "recently_published", return_value=[{"id": "p"}]), \
             mock.patch.object(writer.notion, "page_props", return_value={"title": "t", "meta": {"originalId": "o", "learned": True}}), \
             mock.patch.object(writer.llm, "generate_json") as gen:
            self.assertEqual(writer.learn_from_published(Deadline(280)), [])
        gen.assert_not_called()


if __name__ == "__main__":
    unittest.main()


class OpinionTests(unittest.TestCase):
    def test_mr_blog_gives_his_own_view(self):
        system = prompts.INTERVIEWER_SYSTEM
        self.assertIn("Say what you actually think, first", system)
        self.assertIn("never answer his question with a\n  question", system)
        self.assertNotIn("Then ask exactly ONE question", system)
        opening = prompts.interview_prompt("", "", [], 0)
        self.assertIn("Say what you actually think about it", opening)
        asked = prompts.interview_prompt("", "what do you think of Doomsday vs Dune?", [], 0)
        self.assertIn("give your real opinion in full", asked)
