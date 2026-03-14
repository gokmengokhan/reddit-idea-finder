# Reddit Idea Finder

A read-only Python tool that searches public Reddit posts for unmet needs, frustrations, and product ideas.

## What it does

Scans public subreddits for posts where users express:
- Frustration with something that has no solution
- A wish that a product or tool existed
- A problem they solve manually and painfully
- Repeated complaints about the same gap in existing tools

**Read-only** — no posting, commenting, voting, or modifying any Reddit content.

## Setup

1. Get Reddit API credentials at https://reddit.com/prefs/apps (select "script" type)
2. Copy `.env.example` to `.env` and fill in your credentials
3. Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

```bash
# Default: search built-in subreddit list, last month
python reddit_idea_finder.py

# Custom subreddits and time range
python reddit_idea_finder.py --subreddits Entrepreneur startups --time week

# Limit results and output format
python reddit_idea_finder.py --limit 50 --format csv --output my_results
```

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `--subreddits` | built-in list | Subreddits to search |
| `--limit` | 25 | Max posts per query per subreddit |
| `--time` | month | Time filter: hour, day, week, month, year, all |
| `--output` | results | Output filename (without extension) |
| `--format` | both | Output format: csv, json, or both |

## Output

Results are saved as CSV and/or JSON, sorted by score. Each result includes:
- Post title, text excerpt, author, score, comment count
- Subreddit and permalink
- Matched signal phrases (e.g. "I wish there was", "why is this so hard")

## License

MIT
