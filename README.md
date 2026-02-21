# TrendNest Pinterest Posting Agent

Automated Pinterest pin posting agent for TrendNest. Posts pins to a Pinterest Business account using the Pinterest API v5 with configurable scheduling.

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Get Pinterest API credentials

1. Go to [developers.pinterest.com](https://developers.pinterest.com/apps/) and create an app
2. Generate an access token with the following scopes:
   - `boards:read`
   - `boards:write`
   - `pins:read`
   - `pins:write`
   - `user_accounts:read`

### 3. Create your `.env` file

Copy the example and fill in your values:

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```
PINTEREST_ACCESS_TOKEN=your_pinterest_access_token_here
PINTEREST_BOARD_ID=your_board_id_here
```

### 4. Find your Board ID

Run the following to list all boards and their IDs:

```bash
python post_pins.py --list-boards
```

Copy the Board ID for your target board (e.g., "Kitchen Finds") and paste it into your `.env` file.

## Usage

### Post all pins (with 2-minute delay between each)

```bash
python post_pins.py
```

### Preview pins without posting (dry run)

```bash
python post_pins.py --dry-run
```

### List boards

```bash
python post_pins.py --list-boards
```

### Custom options

```bash
python post_pins.py --delay 60 --destination-link "https://linktr.ee/TrendNest" --pins-file pins.json
```

## Pin Data Format

Edit `pins.json` to customize your pins:

```json
[
  {
    "title": "Pin Title (max 60 chars)",
    "description": "Pin description with #ad #affiliate disclosure",
    "hashtags": "#Hashtag1 #Hashtag2 #Hashtag3",
    "image_url": "https://example.com/image.jpg"
  }
]
```

## File Structure

```
trendnest-pinterest-agent/
  .env.example    # Template for environment variables
  .env            # Your actual credentials (git-ignored)
  .gitignore      # Git ignore rules
  pins.json       # Pin content data
  post_pins.py    # Main posting script
  README.md       # This file
  requirements.txt # Python dependencies
```
