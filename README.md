# Haber Feed

**One news digest a day for Cyprus, Turkey and the world, in Turkish.**

Every hour a GitHub Action reads 15 news feeds. Once a morning Gemini's free tier merges stories about the same event, sorts them into simple categories and publishes them as a page. A Telegram bot sends the top five with a link at 07:00.

It runs entirely on free services. There is no server.

Page: https://barocey.github.io/haber-feed/

## Make your own

1. Fork this repository and edit `sources.json`.
2. Add three secrets under **Settings > Secrets and variables > Actions**: `GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
3. Under **Settings > Pages**, set the source to **GitHub Actions**.
4. Enable the workflow in the **Actions** tab.

The time zone and start hour are at the top of `digest.py`.

## Good to know

- Titles and summaries are written by AI and can be wrong. Every card links to the original stories.
- News content belongs to its publishers.

## License

[MIT](LICENSE)
