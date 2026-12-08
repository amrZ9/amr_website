"""End-to-end pipeline tests with Gemini, Notion and GitHub faked."""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import content, notion, writer  # noqa: E402
from lib.tg import Deadline  # noqa: E402

BODY = "Hook line.\n\n## Why growth teams fail\n\n" + ("Real sentence about growth. " * 120) + \
       "\n\n![chart](NOTION_IMG)\n\n> Quote."


def api_page(page_id="page-1", slug="growth-teams", title="Why Growth Teams Fail"):
    return {
        "id": page_id,
        "url": "https://notion.so/x",
        "cover": {"type": "file", "file": {"url": "https://s3/cover.png"}},
        "properties": {
            "Title": {"title": [{"plain_text": title}]},
            "Slug": {"rich_text": [{"plain_text": slug}]},
            "Status": {"select": {"name": "Draft"}},
            "Primary Keyword": {"rich_text": [{"plain_text": "growth teams"}]},
            "Meta JSON": {"rich_text": [{"plain_text": '{"description": "d", "socialPost": "Read: [LINK]"}'}]},
        },
    }


def api_blocks():
    blocks = []
    for b in notion.markdown_to_blocks(BODY.replace("![chart](NOTION_IMG)", "")):
        kind = b["type"]
        data = dict(b[kind])
        data["rich_text"] = [{**r, "plain_text": r["text"]["content"]} for r in data.get("rich_text", [])]
        blocks.append({"id": "b", "type": kind, kind: data, "has_children": False})
    blocks.append({"id": "img", "type": "image", "has_children": False,
                   "image": {"type": "file", "file": {"url": "https://s3/img.png"}, "caption": []}})
    return blocks


class PublishTests(unittest.TestCase):
    def run_publish(self, existing_files):
        commits = []
        with mock.patch.object(notion, "get_page", return_value=api_page()), \
             mock.patch.object(notion, "list_children", return_value=api_blocks()), \
             mock.patch.object(notion, "update_props") as update_props, \
             mock.patch.object(writer.github, "get_file", side_effect=lambda p: existing_files.get(p)), \
             mock.patch.object(writer.github, "commit_files", side_effect=lambda f, m: commits.append((f, m))), \
             mock.patch.object(writer, "_download_image", return_value=(b"PNGDATA", "png")):
            result = writer.publish("page-1")
        return result, commits, update_props

    def test_new_post_one_commit_with_images(self):
        result, commits, update_props = self.run_publish({})
        self.assertTrue(result["ok"], result)
        files, message = commits[0]
        self.assertEqual(len(commits), 1)
        self.assertIn("content/blog/growth-teams.md", files)
        self.assertTrue(any(p.startswith("public/blog-media/growth-teams/") for p in files))
        post = files["content/blog/growth-teams.md"].decode()
        self.assertIn("](/blog-media/growth-teams/", post)
        self.assertIn('coverImage: "/blog-media/growth-teams/', post)
        self.assertIn('notionId: "page-1"', post)
        self.assertEqual(result["social"], "Read: https://www.amrz9.com/blog/growth-teams")
        args, kwargs = update_props.call_args
        self.assertEqual(args, ("page-1",))
        self.assertEqual((kwargs["status"], kwargs["slug"]), ("Published", "growth-teams"))
        self.assertEqual(kwargs["extra"]["Live URL"], "https://www.amrz9.com/blog/growth-teams")
        self.assertGreater(kwargs["extra"]["Words"], 400)
        self.assertIn("https://www.amrz9.com/blog/growth-teams", result["indexUrls"])

    def test_slug_collision_with_other_post_gets_new_slug(self):
        other = {"sha": "1", "text": '---\ntitle: "Old"\ndate: "2025-01-01"\nnotionId: "someone-else"\n---\n\nx'}
        result, commits, _ = self.run_publish({"content/blog/growth-teams.md": other})
        self.assertIn("content/blog/growth-teams-2.md", commits[0][0])

    def test_republish_keeps_original_date(self):
        mine = {"sha": "1", "text": '---\ntitle: "Old"\ndate: "2025-01-01"\nnotionId: "page-1"\n---\n\nx'}
        result, commits, _ = self.run_publish({"content/blog/growth-teams.md": mine})
        post = commits[0][0]["content/blog/growth-teams.md"].decode()
        self.assertIn('date: "2025-01-01"', post)
        self.assertTrue(result["updated"])
        self.assertTrue(commits[0][1].startswith("Update"))


class DraftPipelineTests(unittest.TestCase):
    def test_pipeline_cleans_and_edits(self):
        written = {
            "slug": "../../Evil Slug", "title": "# Growth Teams", "titleOptions": ["Alt A", "Alt B", "Alt C"],
            "description": "x", "primaryKeyword": "growth teams", "tags": ["Growth"],
            "bodyMarkdown": "# Not allowed\n\nBody", "socialPost": "s [LINK]",
        }
        edited = {"bodyMarkdown": "## Fixed\n\nBetter body", "editorNotes": ["Sharpened hook"]}
        progress = []
        with mock.patch.object(writer.github, "existing_posts", return_value=[]), \
             mock.patch.object(writer.gemini, "generate", return_value={"text": "- fact", "sources": [{"title": "t", "uri": "u"}]}), \
             mock.patch.object(writer, "research_keywords", return_value=["growth teams fail", "why growth teams fail"]), \
             mock.patch.object(writer.llm, "generate_json", side_effect=[written, edited]) as gen:
            draft = writer.run_draft_pipeline("**Amr:** idea", Deadline(280), progress.append)
        self.assertEqual(gen.call_args_list[0].kwargs["tier"], "pro")
        self.assertIn("why growth teams fail", gen.call_args_list[0].args[1])
        self.assertEqual(draft["searchQueries"], ["growth teams fail", "why growth teams fail"])
        self.assertEqual(draft["slug"], "evil-slug")
        self.assertEqual(draft["bodyMarkdown"], "## Fixed\n\nBetter body")
        self.assertEqual(draft["titleOptions"], ["Alt A", "Alt B"])
        self.assertEqual(draft["editorNotes"], ["Sharpened hook"])
        self.assertEqual(len(progress), 4)
        meta = writer.draft_meta(draft)
        self.assertEqual(meta["sources"], [{"title": "t", "uri": "u"}])

    def test_editor_skipped_when_time_is_short(self):
        written = {"slug": "s", "title": "T", "bodyMarkdown": "Body"}
        with mock.patch.object(writer.github, "existing_posts", return_value=[]), \
             mock.patch.object(writer.llm, "generate_json", side_effect=[written]) as gen:
            draft = writer.run_draft_pipeline("t", Deadline(70), lambda m: None)
        self.assertEqual(gen.call_count, 1)
        self.assertEqual(draft["editorNotes"], [])


class RouterTests(unittest.TestCase):
    """Provider failover: one provider down must not break the bot."""

    def setUp(self):
        from lib import claude, gemini, llm
        self.claude, self.gemini, self.llm = claude, gemini, llm

    def test_pro_uses_claude_first_when_configured(self):
        with mock.patch.object(self.claude, "enabled", return_value=True), \
             mock.patch.object(self.claude, "generate", return_value={"text": '{"a": 1}', "model": "claude"}) as c, \
             mock.patch.object(self.gemini, "generate") as g:
            self.assertEqual(self.llm.generate_json("s", "u", Deadline(200), tier="pro"), {"a": 1})
        c.assert_called_once()
        g.assert_not_called()

    def test_gemini_overloaded_falls_back_to_claude(self):
        with mock.patch.object(self.claude, "enabled", return_value=True), \
             mock.patch.object(self.gemini, "generate", side_effect=self.gemini.GeminiError("503 high demand")), \
             mock.patch.object(self.claude, "generate", return_value={"text": "hi", "model": "haiku"}) as c:
            self.assertEqual(self.llm.generate("s", "u", Deadline(200))["text"], "hi")
        self.assertTrue(c.call_args.kwargs["fast"])

    def test_without_claude_key_only_gemini(self):
        with mock.patch.object(self.claude, "enabled", return_value=False), \
             mock.patch.object(self.gemini, "generate", side_effect=self.gemini.GeminiError("down")):
            with self.assertRaises(self.llm.LLMError):
                self.llm.generate("s", "u", Deadline(200), tier="pro")


class GeminiModelTests(unittest.TestCase):
    def test_discovery_picks_newest_stable_and_skips_special_models(self):
        from lib import gemini
        listing = {"models": [
            {"name": "models/gemini-2.5-flash", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/gemini-3.8-flash", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/gemini-3.8-flash-preview-tts", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/gemini-3.8-flash-image", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/gemini-3.9-pro-preview", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/gemini-3.8-pro", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/text-embedding-004", "supportedGenerationMethods": ["embedContent"]},
        ]}
        resp = mock.Mock(**{"json.return_value": listing, "raise_for_status.return_value": None})
        with mock.patch.object(gemini, "_DISCOVERED", None), \
             mock.patch.object(gemini.requests, "get", return_value=resp):
            found = gemini.discover_models()
        self.assertEqual(found["flash"], ["gemini-3.8-flash", "gemini-2.5-flash"])
        self.assertEqual(found["pro"][0], "gemini-3.9-pro-preview")
        self.assertIn("gemini-3.8-pro", found["pro"])

    def test_overloaded_model_is_retried_then_falls_back(self):
        from lib import gemini
        busy = mock.Mock(status_code=503, text="high demand", ok=False)
        good = mock.Mock(status_code=200, ok=True, **{"json.return_value": {
            "candidates": [{"content": {"parts": [{"text": "answer"}]}}]}})
        with mock.patch.object(gemini, "_DISCOVERED", {"flash": ["gemini-3.8-flash"], "pro": []}), \
             mock.patch.object(gemini.config, "GEMINI_MODEL", ""), \
             mock.patch.object(gemini.time, "sleep"), \
             mock.patch.object(gemini.requests, "post", side_effect=[busy, busy, busy, good]) as post:
            result = gemini.generate("s", "u", Deadline(200))
        self.assertEqual(result["text"], "answer")
        self.assertEqual(post.call_count, 4)
        self.assertNotEqual(result["model"], "gemini-3.8-flash")

    def test_retired_model_is_skipped_and_flash_used_for_pro_work(self):
        from lib import gemini
        gone = mock.Mock(status_code=404, ok=False, text="models/gemini-2.5-pro is no longer available to new users")
        good = mock.Mock(status_code=200, ok=True, **{"json.return_value": {
            "candidates": [{"content": {"parts": [{"text": "draft"}]}}]}})
        with mock.patch.object(gemini, "_DISCOVERED", {"flash": ["gemini-3.8-flash"], "pro": ["gemini-2.5-pro"]}), \
             mock.patch.object(gemini, "_DEAD", set()), \
             mock.patch.object(gemini.config, "GEMINI_PRO_MODEL", ""), \
             mock.patch.object(gemini.requests, "post", side_effect=[gone, good]) as post:
            result = gemini.generate("s", "u", Deadline(200), tier="pro")
            self.assertEqual(result["model"], "gemini-3.8-flash")
            self.assertNotIn("gemini-2.5-pro", gemini._models(None, "pro"))
        self.assertEqual(post.call_count, 2)

    def test_quota_error_moves_to_next_model_without_retrying(self):
        from lib import gemini
        daily = mock.Mock(status_code=429, ok=False, text='{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}')
        good = mock.Mock(status_code=200, ok=True, **{"json.return_value": {
            "candidates": [{"content": {"parts": [{"text": "hi"}]}}]}})
        with mock.patch.object(gemini, "_DISCOVERED", {"flash": ["gemini-3.8-flash"], "pro": []}), \
             mock.patch.object(gemini, "_DEAD", set()), \
             mock.patch.object(gemini, "_EXHAUSTED", {}), \
             mock.patch.object(gemini.config, "GEMINI_MODEL", ""), \
             mock.patch.object(gemini.time, "sleep") as sleep, \
             mock.patch.object(gemini.requests, "post", side_effect=[daily, good]) as post:
            result = gemini.generate("s", "u", Deadline(200))
            self.assertIn(post.call_args_list[0].args[0].split("/models/")[1].split(":")[0], gemini._EXHAUSTED)
            with mock.patch.object(gemini, "_models", return_value=[]):
                with self.assertRaises(gemini.GeminiError) as err:
                    gemini.generate("s", "u", Deadline(200))
            self.assertIn("resets at midnight", gemini.friendly(err.exception))
        self.assertEqual(result["text"], "hi")
        self.assertEqual(post.call_count, 2)
        sleep.assert_not_called()

    def test_daily_quota_message(self):
        from lib import gemini
        msg = gemini.friendly(gemini.GeminiError("All Gemini models failed. Last error: x → 429 daily quota"))
        self.assertIn("resets at midnight", msg)


class SeoToolsTests(unittest.TestCase):
    def test_autocomplete_dedupes(self):
        from lib import seo_tools
        with mock.patch.object(seo_tools, "autocomplete", side_effect=lambda q: [q, "growth teams fail"]):
            ideas = seo_tools.keyword_ideas(["Growth Teams"], Deadline(280))
        self.assertEqual(ideas.count("growth teams fail"), 1)
        self.assertIn("why growth teams", ideas)

    def test_indexnow_payload(self):
        from lib import seo_tools
        resp = mock.Mock(status_code=202)
        with mock.patch.object(seo_tools.requests, "post", return_value=resp) as post:
            result = seo_tools.indexnow(["https://www.amrz9.com/blog/x"], Deadline(200))
        self.assertTrue(result["ok"])
        body = post.call_args.kwargs["json"]
        self.assertEqual(body["host"], "www.amrz9.com")
        self.assertEqual(body["keyLocation"], "https://www.amrz9.com/4bc422af65db198d3efe432978d8b375.txt")

    def test_topic_slug_matches_site(self):
        self.assertEqual(writer.taxonomy_slug("Founder & Career"), "founder-and-career")
        self.assertEqual(writer.taxonomy_slug("AI & Building"), "ai-and-building")


class NotionColumnTests(unittest.TestCase):
    def test_missing_columns_are_skipped(self):
        with mock.patch.object(notion, "_SCHEMA", {"Tags": "multi_select", "Words": "number", "Live URL": "url"}):
            props = notion.extra_properties({"Tags": ["AI", "Growth, Strategy"], "Words": 900,
                                             "Live URL": "", "SEO Score": 0.9})
        self.assertEqual(props["Tags"]["multi_select"], [{"name": "AI"}, {"name": "Growth  Strategy"}])
        self.assertEqual(props["Words"], {"number": 900})
        self.assertNotIn("Live URL", props)
        self.assertNotIn("SEO Score", props)


if __name__ == "__main__":
    unittest.main()


class LiteFallbackTests(unittest.TestCase):
    def test_lite_models_are_last_resort(self):
        from lib import gemini
        with mock.patch.object(gemini, "_DISCOVERED", {"flash": ["gemini-3.8-flash"], "pro": [], "lite": ["gemini-3.8-flash-lite"]}), \
             mock.patch.object(gemini, "_DEAD", set()), mock.patch.object(gemini, "_EXHAUSTED", {}), \
             mock.patch.object(gemini.config, "GEMINI_MODEL", ""):
            models = gemini._models(None, "flash")
        self.assertEqual(models[0], "gemini-3.8-flash")
        self.assertIn("gemini-3.8-flash-lite", models)
        self.assertGreater(models.index("gemini-3.8-flash-lite"), models.index("gemini-3.8-flash"))
