# Mr. Blog: AMRz9 blog automation (Telegram → Gemini / Claude → Notion → GitHub)

A Python serverless webhook on Vercel. Mr. Blog interviews you on Telegram, then
researches, writes and edits the post in your voice, saves it to Notion for review,
and publishes it to `content/blog/<slug>.md`, which rebuilds amrz9.com.

## How it works

0. **Ideas.** `/idea <thought>` turns a passing thought into an idea card in Notion (working title,
   keyword, angle, interview questions). `/ideas` lists them by priority; tap one to start the interview.
1. **Interview.** Send a topic as text or a voice note. Mr. Blog asks 2-3 sharp follow-ups
   per turn, knows your published posts, and pushes for fresh angles.
2. **Draft.** Tap **✍️ Draft Article**. The pipeline runs:
   - *Keywords*: real queries people type, from Google Autocomplete (free), fed to the writer.
   - *Research*: Gemini with Google Search grounding gathers supporting facts, flags doubtful claims,
     and notes what top-ranking articles miss.
   - *Write*: Claude (if `ANTHROPIC_API_KEY` is set) or Gemini Pro writes in your voice, with
     internal links to your existing posts.
   - *Automated SEO check*: title and description length, keyword placement, headings, length, links.
   - *Editor pass*: removes invented anecdotes and clichés, sharpens the hook, fixes failed checks.
3. **Review.** You get the SEO score, editor notes and two alternative titles (tap to swap).
   Edit freely in Notion: bold, links, lists, tables, code, images and covers all survive publishing.
   Tap **✏️ Revise** (or `/revise make the intro punchier`) to have Mr. Blog rewrite it. Your
   Notion edits are kept, and the previous version stays in Notion's trash.
4. **Publish.** Tap **🚀 Publish**, then confirm. Images uploaded to Notion are copied into
   `public/blog-media/<slug>/` (Notion's links expire). Everything lands in one commit.
   Republishing keeps the original publish date and updates `updatedAt`. Once the page is live,
   the bot pings IndexNow (Bing, Yandex and others); Google picks it up from the sitemap.
   Notion gets the Live URL, Published Date, word count and SEO score.

5. **Launch.** After publishing you get a ready-to-paste launch kit: a LinkedIn post, a 3-post X
   thread and a one-line WhatsApp/Telegram share, written from the final text. Then Mr. Blog
   suggests links from 1-3 older posts to the new one; tap **Add these links** and they go in with
   one commit (and into those posts' Notion pages, so a republish keeps them).
6. **Schedule.** Set a draft to **Ready** with a **Published Date** in Notion. A daily job (07:00
   Cairo) publishes it that morning. On Sundays the same job sends a short check-in: last post,
   pipeline counts, and your best next idea with a button to start the interview.
7. **Refresh.** `/refresh` lists your oldest posts. Pick one: Mr. Blog researches what changed,
   updates the Notion page for review, and republishing shows an "Updated" date.
8. **Newsletter.** Every post ends with a signup box. Emails are saved in the "📬 Newsletter
   subscribers" row in Notion and you get a Telegram ping per signup; `/subscribers` lists them.
   With `BUTTONDOWN_API_KEY` set, signups also go to Buttondown, and each new post becomes a
   draft newsletter there for you to review and send.

Commands: `/new`, `/idea <thought>`, `/ideas`, `/draft`, `/revise <changes>`, `/drafts`, `/refresh`,
`/subscribers`, `/cancel`, `/status`, `/help`.

**Owner lock.** If `TELEGRAM_ALLOWED_CHAT_ID` is not set, the first private chat that messages the
bot becomes its owner (saved in Notion), and every other chat is ignored.

**Models never block you.** The bot asks Google which Gemini models your key can use and picks the
newest, retries an overloaded model once, then moves to the next one. With an Anthropic key, Claude
and Gemini also cover for each other: if one provider is down, the other answers.

## 1. Notion database

Create a database named **AMRz9 Blog** with these exact columns:
- **Title** (Title)
- **Slug** (Text)
- **Status** (Select: `Draft`, `Published`, `Archived`)
- **Primary Keyword** (Text)
- **Cluster** (Text)
- **Meta JSON** (Text)

Optional columns the bot fills when they exist: **Description** (Text), **Tags** (Multi-select),
**Content Type** (Select), **Priority** (Select), **Published Date** (Date), **Live URL** (URL),
**SEO Score** (Number), **Words** (Number). Status can also have `Idea` and `Ready`.

Create an integration at `https://www.notion.so/my-integrations`, copy the **Internal Integration
Secret**, and share the database with it (`...` → Connections → add your integration).

The bot keeps two helper rows in the database: the active interview session and
"⚙️ Mr. Blog state". Leave them alone.

## 2. Deploy

Push to `main`. Vercel redeploys the bot, and on its first request the bot **sets itself up**:
it registers its own Telegram webhook with a secret and installs the command menu.
Messages sent while that happens are held by Telegram and delivered right after, so nothing is lost.
Send `/status` to the bot to see the webhook, models and any missing settings.

Settings the bot uses (Vercel → Project → Settings → Environment Variables). These are the same
ones the first version needed; nothing new is required:
`TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_CHAT_ID`, `GEMINI_API_KEY`, `NOTION_TOKEN`,
`NOTION_DATABASE_ID`, `GITHUB_TOKEN`, `GITHUB_REPO`, `SITE_URL`.
`TELEGRAM_ALLOWED_CHAT_ID` is optional (see Owner lock above).

Optional: `ANTHROPIC_API_KEY` makes Claude the writer and editor (`CLAUDE_MODEL`, default
`claude-opus-5-5`; `CLAUDE_EFFORT`, default `medium`; `CLAUDE_FAST_MODEL`, default `claude-haiku-5-5`,
used as the chat backup). Without it everything runs on Gemini.

Optional overrides: `GEMINI_MODEL` and `GEMINI_PRO_MODEL` (leave empty to auto-pick the newest),
`GEMINI_FALLBACK_MODELS`, `RESEARCH_ENABLED` (`0` = off), `INDEXNOW_KEY`,
`GITHUB_BRANCH` (default `main`), `TELEGRAM_WEBHOOK_SECRET` (default: derived from the bot token),
`BOT_PUBLIC_URL` (default: the project's production URL from Vercel).

`vercel.json` turns on Fluid compute and allows 300 seconds per request, because drafting
(research + writing + editing) takes 2-4 minutes.

## Security

- Every webhook request must carry the webhook secret (derived from the bot token, so only Telegram and you know it).
- Only `TELEGRAM_ALLOWED_CHAT_ID` can use the bot.
- Telegram retries are de-duplicated by update id, so a slow draft is never written twice.
- Slugs are reduced to `a-z0-9-`; publishing never writes outside `content/blog/` and
  `public/blog-media/`, and never overwrites a different post with the same slug.
- Publishing is blocked if the post has no title, fewer than 150 words, an H1, or placeholders like `[TODO]`.

## Tests

```bash
cd automation && python3 -m unittest discover -s tests -v
```
