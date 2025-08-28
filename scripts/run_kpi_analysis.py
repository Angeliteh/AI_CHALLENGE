#!/usr/bin/env python3
"""
KPI Analysis Script - Execute SQL queries and display results
This script runs the KPI queries and formats the output nicely
"""
import sqlite3
import pandas as pd
from datetime import datetime
import sys
import os

class KPIAnalysis:
    def __init__(self, db_path='data/warehouse.db'):
        """Initialize connection to SQLite database"""
        self.db_path = db_path
        self.conn = None
        self.connect()
    
    def connect(self):
        """Connect to SQLite database"""
        try:
            if not os.path.exists(self.db_path):
                print(f"Database not found: {self.db_path}")
                print("   Run 'python scripts/sqlite_ingestion.py' first")
                sys.exit(1)

            self.conn = sqlite3.connect(self.db_path)
            print(f"Connected to database: {self.db_path}")
        except Exception as e:
            print(f"Error connecting to database: {e}")
            sys.exit(1)
    
    def run_main_kpi_query(self):
        """Run the main KPI comparison query (Challenge requirement)"""
        print("\n MAIN KPI ANALYSIS - Last 30 days vs Prior 30 days")
        print("=" * 80)
        
        # Main query from kpi_queries.sql
        query = """
        WITH date_ranges AS (
            SELECT 
                MAX(date) as max_date,
                DATE(MAX(date), '-29 days') as last_30_start,
                DATE(MAX(date), '-30 days') as prior_30_end,
                DATE(MAX(date), '-59 days') as prior_30_start
            FROM ads_spend
        ),
        
        last_30_days AS (
            SELECT 
                platform,
                SUM(spend) as spend_last_30,
                SUM(conversions) as conversions_last_30,
                CASE 
                    WHEN SUM(conversions) > 0 THEN SUM(spend) / SUM(conversions)
                    ELSE NULL 
                END as cac_last_30,
                CASE 
                    WHEN SUM(spend) > 0 THEN (SUM(conversions) * 100.0) / SUM(spend)
                    ELSE NULL 
                END as roas_last_30
            FROM ads_spend, date_ranges
            WHERE date >= date_ranges.last_30_start
            GROUP BY platform
        ),
        
        prior_30_days AS (
            SELECT 
                platform,
                SUM(spend) as spend_prior_30,
                SUM(conversions) as conversions_prior_30,
                CASE 
                    WHEN SUM(conversions) > 0 THEN SUM(spend) / SUM(conversions)
                    ELSE NULL 
                END as cac_prior_30,
                CASE 
                    WHEN SUM(spend) > 0 THEN (SUM(conversions) * 100.0) / SUM(spend)
                    ELSE NULL 
                END as roas_prior_30
            FROM ads_spend, date_ranges
            WHERE date >= date_ranges.prior_30_start 
              AND date <= date_ranges.prior_30_end
            GROUP BY platform
        )
        
        SELECT 
            l.platform,
            ROUND(l.cac_last_30, 2) as cac_last_30,
            ROUND(p.cac_prior_30, 2) as cac_prior_30,
            ROUND(
                CASE 
                    WHEN p.cac_prior_30 > 0 THEN 
                        ((l.cac_last_30 - p.cac_prior_30) / p.cac_prior_30) * 100
                    ELSE NULL 
                END, 2
            ) as cac_change_pct,
            ROUND(l.roas_last_30, 2) as roas_last_30,
            ROUND(p.roas_prior_30, 2) as roas_prior_30,
            ROUND(
                CASE 
                    WHEN p.roas_prior_30 > 0 THEN 
                        ((l.roas_last_30 - p.roas_prior_30) / p.roas_prior_30) * 100
                    ELSE NULL 
                END, 2
            ) as roas_change_pct,
            ROUND(l.spend_last_30, 2) as spend_last_30,
            ROUND(p.spend_prior_30, 2) as spend_prior_30
        FROM last_30_days l
        LEFT JOIN prior_30_days p ON l.platform = p.platform
        ORDER BY l.platform
        """
        
        try:
            df = pd.read_sql_query(query, self.conn)
            
            if df.empty:
                print("No data returned from query")
                return False
            
            # Display results in a nice format
            print("\n KPI COMPARISON RESULTS:")
            print("-" * 80)
            
            for _, row in df.iterrows():
                platform = row['platform']
                print(f"\n{platform.upper()}:")
                print(f"   CAC:  ${row['cac_last_30']:.2f} (Last 30) vs ${row['cac_prior_30']:.2f} (Prior 30) | Change: {row['cac_change_pct']:+.1f}%")
                print(f"   ROAS: {row['roas_last_30']:.2f}x (Last 30) vs {row['roas_prior_30']:.2f}x (Prior 30) | Change: {row['roas_change_pct']:+.1f}%")
                print(f"   Spend: ${row['spend_last_30']:,.2f} (Last 30) vs ${row['spend_prior_30']:,.2f} (Prior 30)")
            
            # Save results to CSV for API use
            df.to_csv('data/kpi_results.csv', index=False)
            print(f"\n Results saved to: data/kpi_results.csv")
            
            return True
            
        except Exception as e:
            print(f"Error running KPI query: {e}")
            return False
    
    def run_summary_analysis(self):
        """Run summary analysis for validation"""
        print("\n SUMMARY ANALYSIS")
        print("=" * 50)
        
        try:
            # Overall summary
            summary_query = """
            SELECT 
                COUNT(*) as total_records,
                COUNT(DISTINCT platform) as platforms,
                MIN(date) as start_date,
                MAX(date) as end_date,
                ROUND(SUM(spend), 2) as total_spend,
                SUM(conversions) as total_conversions,
                ROUND(SUM(spend) / SUM(conversions), 2) as overall_cac,
                ROUND((SUM(conversions) * 100.0) / SUM(spend), 2) as overall_roas
            FROM ads_spend
            """
            
            cursor = self.conn.execute(summary_query)
            result = cursor.fetchone()
            
            print(f" Dataset Overview:")
            print(f"   Records: {result[0]:,}")
            print(f"   Platforms: {result[1]}")
            print(f"   Date Range: {result[2]} to {result[3]}")
            print(f"   Total Spend: ${result[4]:,.2f}")
            print(f"   Total Conversions: {result[5]:,}")
            print(f"   Overall CAC: ${result[6]:.2f}")
            print(f"   Overall ROAS: {result[7]:.2f}x")
            
            # Platform breakdown
            platform_query = """
            SELECT 
                platform,
                COUNT(*) as records,
                ROUND(SUM(spend), 2) as total_spend,
                SUM(conversions) as total_conversions,
                ROUND(SUM(spend) / SUM(conversions), 2) as platform_cac,
                ROUND((SUM(conversions) * 100.0) / SUM(spend), 2) as platform_roas
            FROM ads_spend
            GROUP BY platform
            ORDER BY total_spend DESC
            """
            
            df_platforms = pd.read_sql_query(platform_query, self.conn)
            
            print(f"\nPlatform Breakdown:")
            for _, row in df_platforms.iterrows():
                print(f"   {row['platform']}: {row['records']:,} records, ${row['total_spend']:,.2f} spend, CAC=${row['platform_cac']:.2f}, ROAS={row['platform_roas']:.2f}x")
            
            return True
            
        except Exception as e:
            print(f"Error running summary analysis: {e}")
            return False
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            print("\nDatabase connection closed")

def main():
    """Main analysis process"""
    print(" STARTING KPI ANALYSIS")
    print("=" * 50)
    
    # Initialize analysis
    analysis = KPIAnalysis()
    
    # Run main KPI analysis (Challenge requirement)
    if not analysis.run_main_kpi_query():
        return False
    
    # Run summary analysis
    if not analysis.run_summary_analysis():
        return False
    
    # Close connection
    analysis.close()
    
    print("\n KPI ANALYSIS COMPLETED SUCCESSFULLY!")
    print(" Next step: Create API endpoint to serve these metrics")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
