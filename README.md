# Summo

Summo is an automated news digest service that cuts through information overload. Instead of scrolling endlessly through news sites, Summo delivers a curated Top 10 of the day's most important stories—organized by category and delivered straight to your email at 9 AM.

## How It Works

Every morning at 8 AM, Summo:
- Fetches fresh articles from multiple news sources
- Identifies when different outlets are covering the same story
- Ranks stories by importance and relevance
- Summarizes each story into a few readable sentences
- Sends you a clean, organized email with the top stories


## Features

**Transparent Ranking** — You see why stories rank higher. Based on cross-source coverage and real importance, not engagement metrics.

**Organized by Category** — Technology, Health, Sports, Business, and more. Find what interests you without the noise.

**Automatic Delivery** — Set it once, get your digest every morning. No scripts to run, no manual steps.

**Duplicate Prevention** — One story, multiple sources. Summo recognizes when outlets cover the same news and groups them together.

## Why Summo?

Most news apps use hidden algorithms to decide what you see. Summo is different—it uses simple, transparent logic to surface genuinely important stories. You're not trying to please advertisers or maximize engagement. You're just trying to stay informed.

Summo does exactly that.

---

## Setup

1. Activate the conda environment:
```bash
conda activate ainewsenv
```

2. Install dependencies:
```bash
pip install numpy<2 sentence-transformers scikit-learn
```

3. Configure credentials in `.env`:
```bash
cp .env.example .env
```

Then fill in your credentials:
```
# Email recipient
RECIPIENT_EMAIL=your-email@gmail.com

# Gmail (App Password - not your regular password)
GMAIL_ADDRESS=your-email@gmail.com
GMAIL_APP_PASSWORD=your-16-char-app-password

# News API Keys
NEWSAPI_KEY=your-newsapi-key
GUARDIAN_API_KEY=your-guardian-key
MEDIASTACK_API_KEY=your-mediastack-key

# Reddit (optional, for breaking news)
REDDIT_CLIENT_ID=your-client-id
REDDIT_CLIENT_SECRET=your-client-secret
```

[See setup_gmail.md](./setup_gmail.md) for detailed instructions on getting each API key.

## Project Structure

```
phases/
├── collect.py      # Phase 1: Fetch articles from news APIs
├── cluster.py      # Phase 2: Group similar articles
├── rank.py         # Phase 3: Score and rank stories
├── summarize.py    # Phase 4: Summarize each cluster
└── export.py       # Phase 5: Export to database

emails/
├── email_builder.py    # Build HTML email template
├── email_tracker.py    # Track sent stories
├── gmail_sender.py     # Send via Gmail
└── __init__.py

run_all.py     # Run phases 1-5
emailer.py     # Send daily digest email

data/
└── news.db     # SQLite database with stories
```

## Workflow

**8:00 AM** (cron): `python run_all.py`
- Collects articles from APIs
- Clusters similar stories
- Ranks by importance
- Generates summaries
- Exports to database

**9:00 AM** (cron): `python emailer.py`
- Loads today's stories from database
- Builds Top 10 list
- Organizes by category
- Sends HTML email

## Manual Execution

```bash
# Run the full pipeline
python run_all.py

# Send digest email
python emailer.py
```

## Output

- **Database**: `data/news.db` with stories table
- **Email**: HTML digest with Top 10 stories + category breakdown
- **Logs**: `logs/digest.log` for cron execution
