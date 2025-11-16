"""
Database module for managing NBA player stats in SQLite.
"""
import sqlite3
import pandas as pd
from typing import Set, Optional


class NBADatabase:
    """Manages NBA player stats in SQLite database."""
    
    def __init__(self, db_path: str = 'nba_stats.db'):
        """
        Initialize database connection.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self._create_tables()
    
    def _create_tables(self):
        """Create database tables if they don't exist."""
        cursor = self.conn.cursor()
        
        # Player game logs table with all columns
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS player_game_logs (
            SEASON_YEAR TEXT,
            PLAYER_ID INTEGER,
            PLAYER_NAME TEXT,
            NICKNAME TEXT,
            TEAM_ID INTEGER,
            TEAM_ABBREVIATION TEXT,
            TEAM_NAME TEXT,
            GAME_ID TEXT,
            GAME_DATE TEXT,
            MATCHUP TEXT,
            WL TEXT,
            MIN INTEGER,
            FGM INTEGER,
            FGA INTEGER,
            FG_PCT REAL,
            FG3M INTEGER,
            FG3A INTEGER,
            FG3_PCT REAL,
            FTM INTEGER,
            FTA INTEGER,
            FT_PCT REAL,
            OREB INTEGER,
            DREB INTEGER,
            REB INTEGER,
            AST INTEGER,
            TOV INTEGER,
            STL INTEGER,
            BLK INTEGER,
            BLKA INTEGER,
            PF INTEGER,
            PFD INTEGER,
            PTS INTEGER,
            PLUS_MINUS INTEGER,
            NBA_FANTASY_PTS REAL,
            DD2 INTEGER,
            TD3 INTEGER,
            WNBA_FANTASY_PTS REAL,
            GP_RANK INTEGER,
            W_RANK INTEGER,
            L_RANK INTEGER,
            W_PCT_RANK INTEGER,
            MIN_RANK INTEGER,
            FGM_RANK INTEGER,
            FGA_RANK INTEGER,
            FG_PCT_RANK INTEGER,
            FG3M_RANK INTEGER,
            FG3A_RANK INTEGER,
            FG3_PCT_RANK INTEGER,
            FTM_RANK INTEGER,
            FTA_RANK INTEGER,
            FT_PCT_RANK INTEGER,
            OREB_RANK INTEGER,
            DREB_RANK INTEGER,
            REB_RANK INTEGER,
            AST_RANK INTEGER,
            TOV_RANK INTEGER,
            STL_RANK INTEGER,
            BLK_RANK INTEGER,
            BLKA_RANK INTEGER,
            PF_RANK INTEGER,
            PFD_RANK INTEGER,
            PTS_RANK INTEGER,
            PLUS_MINUS_RANK INTEGER,
            NBA_FANTASY_PTS_RANK INTEGER,
            DD2_RANK INTEGER,
            TD3_RANK INTEGER,
            WNBA_FANTASY_PTS_RANK INTEGER,
            AVAILABLE_FLAG TEXT,
            MIN_SEC TEXT,
            TEAM_COUNT INTEGER,
            PRIMARY KEY (PLAYER_ID, GAME_ID)
        )
        ''')
        
        # Create index on game_id for faster lookups
        cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_game_id ON player_game_logs(GAME_ID)
        ''')
        
        # Create index on player_id for faster lookups
        cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_player_id ON player_game_logs(PLAYER_ID)
        ''')
        
        # Create index on game_date for faster lookups
        cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_game_date ON player_game_logs(GAME_DATE)
        ''')
        
        self.conn.commit()
    
    def get_existing_game_ids(self) -> Set[str]:
        """
        Get set of all game IDs already in the database.
        
        Returns:
            Set of game IDs
        """
        cursor = self.conn.cursor()
        cursor.execute('SELECT DISTINCT GAME_ID FROM player_game_logs')
        return {row[0] for row in cursor.fetchall()}
    
    def get_existing_player_game_pairs(self) -> Set[tuple]:
        """
        Get set of all (player_id, game_id) pairs already in the database.
        
        Returns:
            Set of (player_id, game_id) tuples
        """
        cursor = self.conn.cursor()
        cursor.execute('SELECT DISTINCT PLAYER_ID, GAME_ID FROM player_game_logs')
        return {(row[0], row[1]) for row in cursor.fetchall()}
    
    def insert_game_logs(self, df: pd.DataFrame, if_exists: str = 'append', chunk_size: int = 100) -> int:
        """
        Insert player game logs into the database.
        
        Args:
            df: DataFrame containing player game log data
            if_exists: What to do if table exists ('append', 'replace', 'fail')
            chunk_size: Number of rows to insert per chunk (default: 100)
                       Reduced to avoid SQLite's variable limit
        
        Returns:
            Number of rows inserted
        """
        if df.empty:
            return 0
        
        # Column names should already be uppercase from the calling code
        # But ensure they are uppercase just in case
        df.columns = df.columns.str.upper()
        
        # Remove duplicates based on player_id and game_id before inserting
        existing_pairs = self.get_existing_player_game_pairs()
        
        # Create a set of (player_id, game_id) from the dataframe
        df_pairs = set(zip(df['PLAYER_ID'], df['GAME_ID']))
        
        # Find new pairs that don't exist in database
        new_pairs = df_pairs - existing_pairs
        
        if not new_pairs:
            return 0
        
        # Filter dataframe to only include new records
        # Use vectorized operations for better performance
        # Create Series of tuples and check membership
        pairs_series = pd.Series(list(zip(df['PLAYER_ID'], df['GAME_ID'])))
        mask = pairs_series.isin(new_pairs)
        new_df = df[mask].copy()
        
        if new_df.empty:
            return 0
        
        # Insert into database in chunks to avoid SQLite's variable limit
        # SQLite has a limit of ~999 variables per statement
        # When using method='multi', pandas creates: INSERT INTO ... VALUES (?,?), (?,?), ...
        # With ~30 columns, we need: 999 / 30 ≈ 33 rows max per chunk to be safe
        # Using a conservative chunk size of 30 rows
        total_rows = len(new_df)
        rows_inserted = 0
        
        # Calculate safe chunk size based on number of columns
        # SQLite limit is typically 999 variables per statement
        num_columns = len(new_df.columns)
        if num_columns > 0:
            # For method='multi', each row needs num_columns variables
            # So max rows = 999 / num_columns, use 80% of that for safety
            max_rows_per_chunk = int((999 / num_columns) * 0.8)
            safe_chunk_size = min(chunk_size, max(25, max_rows_per_chunk))
        else:
            safe_chunk_size = chunk_size
        
        print(f"  Inserting {total_rows:,} rows in chunks of {safe_chunk_size:,}...")
        
        for i in range(0, total_rows, safe_chunk_size):
            chunk = new_df.iloc[i:i + safe_chunk_size]
            # Use method=None (default) which uses individual INSERTs or let pandas handle chunking
            # This avoids the variable limit issue
            chunk.to_sql(
                'player_game_logs',
                self.conn,
                if_exists='append',
                index=False
            )
            rows_inserted += len(chunk)
            self.conn.commit()
            
            # Progress indicator for large inserts
            if (i + safe_chunk_size) % (safe_chunk_size * 10) == 0 or (i + safe_chunk_size) >= total_rows:
                print(f"  Inserted {min(i + safe_chunk_size, total_rows):,} / {total_rows:,} rows...")
        
        return rows_inserted
    
    def get_game_count(self) -> int:
        """
        Get total number of game records in the database.
        
        Returns:
            Number of game records
        """
        cursor = self.conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM player_game_logs')
        return cursor.fetchone()[0]
    
    def get_unique_games_count(self) -> int:
        """
        Get number of unique games in the database.
        
        Returns:
            Number of unique games
        """
        cursor = self.conn.cursor()
        cursor.execute('SELECT COUNT(DISTINCT GAME_ID) FROM player_game_logs')
        return cursor.fetchone()[0]
    
    def get_unique_players_count(self) -> int:
        """
        Get number of unique players in the database.
        
        Returns:
            Number of unique players
        """
        cursor = self.conn.cursor()
        cursor.execute('SELECT COUNT(DISTINCT PLAYER_ID) FROM player_game_logs')
        return cursor.fetchone()[0]
    
    def close(self):
        """Close database connection."""
        self.conn.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

