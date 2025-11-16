"""
Main script to scrape NBA player stats for the 2025-26 season and populate SQLite database.
Checks for missing game data and populates it.
"""
import argparse
import os
import time
import pandas as pd
from nba_api.stats.endpoints import playergamelogs
from database import NBADatabase


def fetch_player_game_logs(season: str = '2025-26'):
    """
    Fetch all player game logs for a given season.
    
    Args:
        season: NBA season (e.g., '2025-26')
    
    Returns:
        DataFrame containing player game logs
    """
    print(f"Fetching player game logs for season {season}...")
    
    try:
        # Fetch all player game logs for the season
        game_logs = playergamelogs.PlayerGameLogs(season_nullable=season)
        df = game_logs.get_data_frames()[0]
        
        print(f"Successfully fetched {len(df)} player game log records")
        return df
    
    except Exception as e:
        print(f"Error fetching player game logs: {e}")
        print("Retrying with a delay...")
        time.sleep(5)
        
        try:
            game_logs = playergamelogs.PlayerGameLogs(season_nullable=season)
            df = game_logs.get_data_frames()[0]
            print(f"Successfully fetched {len(df)} player game log records on retry")
            return df
        except Exception as retry_error:
            print(f"Error on retry: {retry_error}")
            raise


def load_player_game_logs_from_csv(csv_path: str = 'exported_player_game_logs.txt'):
    """
    Load player game logs from a CSV file.
    
    Args:
        csv_path: Path to the CSV file (tab-separated)
    
    Returns:
        DataFrame containing player game logs
    """
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    
    print(f"Loading player game logs from CSV file: {csv_path}...")
    
    try:
        # Load tab-separated CSV file
        df = pd.read_csv(csv_path, sep='\t')
        print(f"Successfully loaded {len(df)} player game log records from CSV")
        return df
    except Exception as e:
        print(f"Error loading CSV file: {e}")
        raise


def main():
    """Main function to populate database with NBA player stats."""
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description='Scrape NBA player stats and populate SQLite database'
    )
    parser.add_argument(
        '--load_from_csv',
        action='store_true',
        help='Load data from CSV file instead of making API call'
    )
    parser.add_argument(
        '--csv_path',
        type=str,
        default='loaded_csv/exported_player_game_logs.txt',
        help='Path to CSV file (default: exported_player_game_logs.txt)'
    )
    parser.add_argument(
        '--season',
        type=str,
        default='2025-26',
        help='NBA season (default: 2025-26)'
    )
    args = parser.parse_args()
    
    season = args.season
    load_from_csv = args.load_from_csv
    csv_path = args.csv_path
    
    print("=" * 60)
    print("NBA Player Stats Scraper - 2025-26 Season (including pre-season)")
    print("=" * 60)
    
    # Initialize database
    db = NBADatabase()
    
    try:
        # Get current database stats
        existing_count = db.get_game_count()
        unique_games = db.get_unique_games_count()
        unique_players = db.get_unique_players_count()
        
        print(f"\nCurrent database status:")
        print(f"  - Total game records: {existing_count:,}")
        print(f"  - Unique games: {unique_games:,}")
        print(f"  - Unique players: {unique_players:,}")
        
        # Load data from CSV or fetch from API
        if load_from_csv:
            print(f"\nLoading data from CSV file: {csv_path}...")
            df = load_player_game_logs_from_csv(csv_path)
        else:
            print(f"\nFetching data from NBA API for season {season}...")
            df = fetch_player_game_logs(season)
        
        if df.empty:
            print("No data loaded. Exiting.")
            return
        
        print(f"\nAnalyzing data...")
        data_source = "CSV file" if load_from_csv else "API"
        print(f"  - Total records loaded from {data_source}: {len(df):,}")
        
        # Normalize column names to uppercase for consistency
        df.columns = df.columns.str.upper()
        
        print(f"  - Unique games in data: {df['GAME_ID'].nunique():,}")
        print(f"  - Unique players in data: {df['PLAYER_ID'].nunique():,}")
        
        # Check for missing data
        existing_pairs = db.get_existing_player_game_pairs()
        df_pairs = set(zip(df['PLAYER_ID'], df['GAME_ID']))
        missing_pairs = df_pairs - existing_pairs
        
        print(f"\nMissing data analysis:")
        print(f"  - Existing player-game pairs in DB: {len(existing_pairs):,}")
        print(f"  - Player-game pairs in loaded data: {len(df_pairs):,}")
        print(f"  - Missing player-game pairs: {len(missing_pairs):,}")
        
        if not missing_pairs:
            print("\n✅ Database is up to date! No missing data.")
            return
        
        # Insert missing data
        print(f"\nInserting {len(missing_pairs):,} missing records...")
        
        # Only export to CSV if data was fetched from API (not from CSV)
        if not load_from_csv:
            df.to_csv("exported_player_game_logs.txt", sep="\t", index=False)
            print(f"Exported fetched data to exported_player_game_logs.txt")
        

        rows_inserted = db.insert_game_logs(df)
        
        print(f"\n✅ Successfully inserted {rows_inserted:,} new records!")
        
        # Get updated database stats
        updated_count = db.get_game_count()
        updated_games = db.get_unique_games_count()
        updated_players = db.get_unique_players_count()
        
        print(f"\nUpdated database status:")
        print(f"  - Total game records: {updated_count:,} (+{updated_count - existing_count:,})")
        print(f"  - Unique games: {updated_games:,} (+{updated_games - unique_games:,})")
        print(f"  - Unique players: {updated_players:,} (+{updated_players - unique_players:,})")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()
        print("\n" + "=" * 60)
        print("Done!")
        print("=" * 60)


if __name__ == '__main__':
    main()
