# Changelog

## Revision 5 - release candidate
- Copper/amber theme, single typeface (Sora), new logo and robot mascot; split login / sign-up.
- AI connected: type + priority (scikit-learn) and optional sentiment (Hugging Face) are predicted when a ticket is submitted; agents can review and correct them.
- New tickets start as **Pending**. All five statuses appear in the statistics.
- Sentiment hidden from customers (agent / manager only).
- Performance: cached reads, fragments, DB indexes, model warm-up at start.
- Toasts (top-right), consistent input borders, no `#` in ticket numbers.
- Repository clean-up: `.gitignore` fixed, local database removed from the repo, `app/pages` renamed `app/views`, `noetbooks` renamed `notebooks`, dead dashboards removed, `src/predict.py` path fixed, new test-suite and CI workflow.
