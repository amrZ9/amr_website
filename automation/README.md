# AMRz9 Blog Automation (Telegram → Gemini → Notion → GitHub)

Lean Python serverless webhook for Vercel.

## 1. Create Your Notion Database
Create a Notion database named **AMRz9 Blog** with these exact columns:
- **Title** (Title)
- **Slug** (Text)
- **Status** (Select: `Draft`, `Published`, `Archived`)
- **Primary Keyword** (Text)
- **Cluster** (Text)
- **Meta JSON** (Text)

Then create a Notion Integration at `https://www.notion.so/my-integrations`, copy the **Internal Integration Secret**, and share the **AMRz9 Blog** database with that integration (`...` → Connections → Add your integration).

## 2. Deploy `automation/` on Vercel
1. In Vercel, click **Add New Project** → import `amrZ9/amr_website`.
2. Set **Root Directory** to `automation`.
3. Add these **Environment Variables**:
   - `TELEGRAM_BOT_TOKEN` — from `@BotFather` on Telegram
   - `TELEGRAM_ALLOWED_CHAT_ID` — send `/start` to your bot to see your chat ID
   - `GEMINI_API_KEY` — from `https://aistudio.google.com/apikey`
   - `NOTION_TOKEN` — your Notion Internal Integration Secret
   - `NOTION_DATABASE_ID` — the 32-char ID from your Notion database URL
   - `GITHUB_TOKEN` — GitHub fine-grained token with `Contents: Read & Write` on `amrZ9/amr_website`
   - `GITHUB_REPO` — `amrZ9/amr_website`
   - `SITE_URL` — `https://amrz9.com`
4. Click **Deploy** and copy your new Vercel URL (e.g. `https://amrz9-blog-bot.vercel.app`).

## 3. Connect Telegram Webhook (One-Time URL)
Open this URL once in your browser (replace `<TOKEN>` and `<VERCEL_URL>`):

```
https://api.telegram.org/bot<TOKEN>/setWebhook?url=https://<VERCEL_URL>/api/telegram
```

Done! Send a voice note or text idea to your bot on Telegram.
