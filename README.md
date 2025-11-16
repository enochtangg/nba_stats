# NBA Stats Scraper

A Python application to scrape NBA player statistics from the 2025-26 season (including pre-season games) and store them in a SQLite database. The script automatically identifies and populates missing game data.

## Features

- Fetches all player game logs for the 2025-26 NBA season using the [nba_api](https://github.com/swar/nba_api) package
- Stores data in a SQLite database (`nba_stats.db`)
- Automatically detects and populates missing game data
- Handles duplicate records and prevents data redundancy
- Provides detailed statistics about the database contents

## Requirements

- Python 3.7+
- Virtual environment (recommended)

## Installation

1. Clone or download this repository

2. Set up the virtual environment and install dependencies:
```bash
make setup
```

Or manually:
```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

### Run the main script

The main script will:
1. Connect to the SQLite database
2. Check existing data
3. Fetch latest player game logs from the NBA API
4. Identify missing game data
5. Populate missing records

```bash
make run
```

Or manually:
```bash
.venv/bin/python3 main.py
```

### Makefile Commands

- `make setup` - Create virtual environment and install requirements
- `make install` - Install/update requirements (requires .venv to exist)
- `make run` - Run the main script
- `make help` - Show available commands

## Database Schema

The database contains a single table `player_game_logs` with the following key fields:

- `PLAYER_ID` - Unique player identifier
- `PLAYER_NAME` - Player name
- `GAME_ID` - Unique game identifier
- `GAME_DATE` - Date of the game
- `TEAM_ABBREVIATION` - Team abbreviation
- `PTS` - Points scored
- `REB` - Rebounds
- `AST` - Assists
- `STL` - Steals
- `BLK` - Blocks
- And many more statistical fields...

The table uses a composite primary key on `(PLAYER_ID, GAME_ID)` to prevent duplicate records.

## How It Works

1. **Database Initialization**: On first run, the script creates the SQLite database and required tables
2. **Data Fetching**: Fetches all player game logs for the 2025-26 season from the NBA API
3. **Missing Data Detection**: Compares fetched data with existing database records
4. **Data Population**: Inserts only new/missing player-game records
5. **Statistics**: Displays summary statistics before and after data insertion

## API Rate Limiting

The NBA API may have rate limits. The script includes basic error handling and retry logic. If you encounter rate limiting issues:

- Wait a few minutes between runs
- The script will automatically skip records that already exist in the database

## Database Location

The SQLite database file (`nba_stats.db`) is created in the project root directory.

## Querying the Database

You can query the database using SQLite directly:

```bash
sqlite3 nba_stats.db
```

Example queries:

```sql
-- Get total number of games
SELECT COUNT(DISTINCT GAME_ID) FROM player_game_logs;

-- Get top scorers
SELECT PLAYER_NAME, SUM(PTS) as total_points 
FROM player_game_logs 
GROUP BY PLAYER_NAME 
ORDER BY total_points DESC 
LIMIT 10;

-- Get games for a specific player
SELECT GAME_DATE, MATCHUP, PTS, REB, AST 
FROM player_game_logs 
WHERE PLAYER_NAME = 'LeBron James' 
ORDER BY GAME_DATE DESC;
```

## Notes

- The script fetches data for the 2025-26 NBA season
- Data is fetched from the official NBA.com API via the nba_api package
- The script is idempotent - running it multiple times will only add new data
- Missing data detection is based on the composite key (PLAYER_ID, GAME_ID)

## License

MIT License

