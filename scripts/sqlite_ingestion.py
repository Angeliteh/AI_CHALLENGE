
"""
SQLite Ingestion Script for ads_spend data (Alternative to DuckDB)
This script handles the data ingestion with metadata tracking using SQLite
"""
import sqlite3
import pandas as pd
import uuid
from datetime import datetime
import os
import sys

class SQLiteIngestion:
    def __init__(self, db_path='data/warehouse.db'):
        """Initialize SQLite connection"""
        self.db_path = db_path
        self.conn = None
        self.connect()
    
    def connect(self):
        """Connect to SQLite"""
        try:
            # Ensure data directory exists
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            self.conn = sqlite3.connect(self.db_path)
            self.conn.execute("PRAGMA foreign_keys = ON")
            print(f"Connected to SQLite: {self.db_path}")
        except Exception as e:
            print(f"Error connecting to SQLite: {e}")
            sys.exit(1)
    
    def create_tables(self):
        """Create tables for ads spend data"""
        try:
            # Drop table if exists
            self.conn.execute("DROP TABLE IF EXISTS ads_spend")
            self.conn.execute("DROP TABLE IF EXISTS ads_spend_daily_summary")
            
            # Create main table
            create_table_sql = """
            CREATE TABLE ads_spend (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL,
                platform TEXT NOT NULL,
                account TEXT NOT NULL,
                campaign TEXT NOT NULL,
                country TEXT NOT NULL,
                device TEXT NOT NULL,
                spend REAL NOT NULL CHECK (spend >= 0),
                clicks INTEGER NOT NULL CHECK (clicks >= 0),
                impressions INTEGER NOT NULL CHECK (impressions >= 0),
                conversions INTEGER NOT NULL CHECK (conversions >= 0),
                load_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                source_file_name TEXT DEFAULT 'ads_spend.csv',
                batch_id TEXT
            )
            """
            
            self.conn.execute(create_table_sql)
            
            # Create indexes
            self.conn.execute("CREATE INDEX idx_ads_spend_date ON ads_spend(date)")
            self.conn.execute("CREATE INDEX idx_ads_spend_platform ON ads_spend(platform)")
            self.conn.execute("CREATE INDEX idx_ads_spend_date_platform ON ads_spend(date, platform)")
            
            # Create summary table
            summary_table_sql = """
            CREATE TABLE ads_spend_daily_summary (
                date DATE,
                platform TEXT,
                record_count INTEGER,
                total_spend REAL,
                total_clicks INTEGER,
                total_impressions INTEGER,
                total_conversions INTEGER,
                avg_cac REAL,
                avg_roas REAL,
                first_load_date TIMESTAMP,
                last_load_date TIMESTAMP,
                PRIMARY KEY (date, platform)
            )
            """
            
            self.conn.execute(summary_table_sql)
            self.conn.commit()
            
            print("Tables created successfully")
            return True

        except Exception as e:
            print(f"Error creating tables: {e}")
            return False
    
    def ingest_csv(self, csv_path='ads_spend.csv', batch_id=None):
        """Ingest CSV data with metadata"""
        try:
            # Generate batch ID if not provided
            if batch_id is None:
                batch_id = str(uuid.uuid4())
            
            # Get file info
            file_name = os.path.basename(csv_path)
            load_timestamp = datetime.now().isoformat()
            
            print(f"Starting ingestion...")
            print(f"   File: {file_name}")
            print(f"   Batch ID: {batch_id}")
            print(f"   Load time: {load_timestamp}")
            
            # Load CSV
            df = pd.read_csv(csv_path)
            
            # Add metadata columns
            df['load_date'] = load_timestamp
            df['source_file_name'] = file_name
            df['batch_id'] = batch_id
            
            # Clear existing data
            self.conn.execute("DELETE FROM ads_spend")
            
            # Insert data
            df.to_sql('ads_spend', self.conn, if_exists='append', index=False)
            
            # Verify insertion
            cursor = self.conn.execute("SELECT COUNT(*) FROM ads_spend")
            total_records = cursor.fetchone()[0]
            
            self.conn.commit()
            
            print(f"Ingestion completed!")
            print(f"   Records inserted: {total_records:,}")

            # Update summary table
            self.update_summary_table()

            return True, total_records, batch_id

        except Exception as e:
            print(f"Error during ingestion: {e}")
            return False, 0, None
    
    def update_summary_table(self):
        """Update the daily summary table"""
        try:
            # Clear summary table
            self.conn.execute("DELETE FROM ads_spend_daily_summary")
            
            # Insert aggregated data
            summary_query = """
            INSERT INTO ads_spend_daily_summary
            SELECT 
                date,
                platform,
                COUNT(*) as record_count,
                SUM(spend) as total_spend,
                SUM(clicks) as total_clicks,
                SUM(impressions) as total_impressions,
                SUM(conversions) as total_conversions,
                AVG(CASE WHEN conversions > 0 THEN spend / conversions END) as avg_cac,
                AVG(CASE WHEN spend > 0 THEN (conversions * 100.0) / spend END) as avg_roas,
                MIN(load_date) as first_load_date,
                MAX(load_date) as last_load_date
            FROM ads_spend
            GROUP BY date, platform
            """
            
            self.conn.execute(summary_query)
            self.conn.commit()
            print("Summary table updated")

        except Exception as e:
            print(f"Error updating summary table: {e}")
    
    def validate_data(self):
        """Validate ingested data"""
        try:
            print("\n VALIDATING DATA...")
            
            # Basic counts
            cursor = self.conn.execute("SELECT COUNT(*) FROM ads_spend")
            total_records = cursor.fetchone()[0]
            
            cursor = self.conn.execute("SELECT DISTINCT platform FROM ads_spend")
            platforms = [row[0] for row in cursor.fetchall()]
            
            cursor = self.conn.execute("SELECT MIN(date), MAX(date) FROM ads_spend")
            date_range = cursor.fetchone()
            
            print(f"   Total records: {total_records:,}")
            print(f"   Platforms: {platforms}")
            print(f"   Date range: {date_range[0]} to {date_range[1]}")
            
            # Data quality checks
            cursor = self.conn.execute("SELECT COUNT(*) FROM ads_spend WHERE conversions = 0")
            zero_conversions = cursor.fetchone()[0]
            
            cursor = self.conn.execute("SELECT COUNT(*) FROM ads_spend WHERE spend = 0")
            zero_spend = cursor.fetchone()[0]
            
            print(f"   Zero conversions: {zero_conversions}")
            print(f"   Zero spend: {zero_spend}")
            
            # Sample KPI calculation
            kpi_query = """
            SELECT 
                platform,
                AVG(CASE WHEN conversions > 0 THEN spend / conversions END) as avg_cac,
                AVG(CASE WHEN spend > 0 THEN (conversions * 100.0) / spend END) as avg_roas
            FROM ads_spend 
            GROUP BY platform
            """
            
            cursor = self.conn.execute(kpi_query)
            sample_kpis = cursor.fetchall()
            
            print(f"\n   Sample KPIs by platform:")
            for platform, cac, roas in sample_kpis:
                if cac and roas:
                    print(f"     {platform}: CAC=${cac:.2f}, ROAS={roas:.2f}x")
            
            print("Data validation completed")
            return True

        except Exception as e:
            print(f"Error during validation: {e}")
            return False
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            print("Database connection closed")

def main():
    """Main ingestion process"""
    print("STARTING SQLITE INGESTION PROCESS")
    print("=" * 50)
    
    # Initialize ingestion
    ingestion = SQLiteIngestion()
    
    # Create tables
    if not ingestion.create_tables():
        return False
    
    # Ingest data
    success, records, batch_id = ingestion.ingest_csv()
    if not success:
        return False
    
    # Validate data
    if not ingestion.validate_data():
        return False
    
    # Close connection
    ingestion.close()
    
    print("\n INGESTION PROCESS COMPLETED SUCCESSFULLY!")
    print(f"   Records processed: {records:,}")
    print(f"   Batch ID: {batch_id}")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
