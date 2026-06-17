"""
Migration script to add season support to existing database.
Run this ONCE to update your database schema.
"""
import os
from sqlalchemy import create_engine, text

# Get database URL from environment or use default
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/game_ops"
)

def run_migration():
    """Add season-related columns and tables to existing database"""
    engine = create_engine(DATABASE_URL)
    
    with engine.connect() as conn:
        print("Starting migration...")
        
        # 1. Create seasons table
        print("Creating seasons table...")
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS seasons (
                id SERIAL PRIMARY KEY,
                season_id VARCHAR NOT NULL UNIQUE,
                name VARCHAR NOT NULL,
                start_date TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
                end_date TIMESTAMP WITH TIME ZONE,
                is_active BOOLEAN DEFAULT TRUE
            );
        """))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_seasons_active ON seasons(is_active);"))
        print("✓ Seasons table created")
        
        # 2. Insert default season
        print("Creating default season...")
        conn.execute(text("""
            INSERT INTO seasons (season_id, name, is_active)
            VALUES ('season_1', 'Season 1', TRUE)
            ON CONFLICT (season_id) DO NOTHING;
        """))
        print("✓ Default season created")
        
        # 3. Add season_id to matches table
        print("Adding season_id column to matches table...")
        conn.execute(text("""
            ALTER TABLE matches 
            ADD COLUMN IF NOT EXISTS season_id VARCHAR NOT NULL DEFAULT 'season_1';
        """))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_matches_season ON matches(season_id);"))
        print("✓ season_id column added to matches")
        
        # 4. Add anomaly_tier and anomaly_reason to match_validation table
        print("Adding anomaly columns to match_validation table...")
        conn.execute(text("""
            ALTER TABLE match_validation 
            ADD COLUMN IF NOT EXISTS anomaly_tier VARCHAR;
        """))
        conn.execute(text("""
            ALTER TABLE match_validation 
            ADD COLUMN IF NOT EXISTS anomaly_reason TEXT;
        """))
        print("✓ Anomaly columns added to match_validation")
        
        # Commit all changes
        conn.commit()
        
        print("\n✅ Migration completed successfully!")
        print("\nYou can now start the backend server:")
        print("  python main.py")

if __name__ == "__main__":
    try:
        run_migration()
    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        print("\nPlease check:")
        print("1. PostgreSQL is running")
        print("2. Database 'game_ops' exists")
        print("3. DATABASE_URL environment variable is correct")
        print(f"   Current: {DATABASE_URL}")
