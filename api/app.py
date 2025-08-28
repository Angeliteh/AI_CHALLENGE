#!/usr/bin/env python3
"""
Flask API for Ads Spend Metrics
Provides /metrics endpoint with date range parameters
"""
from flask import Flask, request, jsonify
import sqlite3
import pandas as pd
from datetime import datetime, timedelta
import os
import sys
from dotenv import load_dotenv
from conversational_agent import ConversationalAgent

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Configuration
DATABASE_PATH = os.getenv('DATABASE_PATH', 'data/warehouse.db')

class MetricsAPI:
    def __init__(self, db_path=DATABASE_PATH):
        self.db_path = db_path
    
    def get_connection(self):
        """Get database connection"""
        if not os.path.exists(self.db_path):
            raise Exception(f"Database not found: {self.db_path}")
        return sqlite3.connect(self.db_path)
    
    def validate_date(self, date_str):
        """Validate and parse date string"""
        try:
            return datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            raise ValueError(f"Invalid date format: {date_str}. Use YYYY-MM-DD")
    
    def get_metrics(self, start_date=None, end_date=None):
        """Get metrics for specified date range"""
        conn = self.get_connection()
        
        try:
            # If no dates provided, use last 30 days vs prior 30 days (default behavior)
            if not start_date or not end_date:
                return self.get_default_comparison(conn)
            
            # Validate dates
            start_dt = self.validate_date(start_date)
            end_dt = self.validate_date(end_date)
            
            if start_dt > end_dt:
                raise ValueError("Start date must be before end date")
            
            # Get metrics for specified range
            return self.get_range_metrics(conn, start_dt, end_dt)
            
        finally:
            conn.close()
    
    def get_default_comparison(self, conn):
        """Get default last 30 vs prior 30 comparison"""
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
                SUM(spend) as spend,
                SUM(conversions) as conversions,
                CASE 
                    WHEN SUM(conversions) > 0 THEN SUM(spend) / SUM(conversions)
                    ELSE NULL 
                END as cac,
                CASE 
                    WHEN SUM(spend) > 0 THEN (SUM(conversions) * 100.0) / SUM(spend)
                    ELSE NULL 
                END as roas
            FROM ads_spend, date_ranges
            WHERE date >= date_ranges.last_30_start
            GROUP BY platform
        ),
        
        prior_30_days AS (
            SELECT 
                platform,
                SUM(spend) as spend,
                SUM(conversions) as conversions,
                CASE 
                    WHEN SUM(conversions) > 0 THEN SUM(spend) / SUM(conversions)
                    ELSE NULL 
                END as cac,
                CASE 
                    WHEN SUM(spend) > 0 THEN (SUM(conversions) * 100.0) / SUM(spend)
                    ELSE NULL 
                END as roas
            FROM ads_spend, date_ranges
            WHERE date >= date_ranges.prior_30_start 
              AND date <= date_ranges.prior_30_end
            GROUP BY platform
        )
        
        SELECT 
            l.platform,
            ROUND(l.cac, 2) as cac_last_30,
            ROUND(p.cac, 2) as cac_prior_30,
            ROUND(
                CASE 
                    WHEN p.cac > 0 THEN ((l.cac - p.cac) / p.cac) * 100
                    ELSE NULL 
                END, 2
            ) as cac_change_pct,
            ROUND(l.roas, 2) as roas_last_30,
            ROUND(p.roas, 2) as roas_prior_30,
            ROUND(
                CASE 
                    WHEN p.roas > 0 THEN ((l.roas - p.roas) / p.roas) * 100
                    ELSE NULL 
                END, 2
            ) as roas_change_pct,
            ROUND(l.spend, 2) as spend_last_30,
            ROUND(p.spend, 2) as spend_prior_30
        FROM last_30_days l
        LEFT JOIN prior_30_days p ON l.platform = p.platform
        ORDER BY l.platform
        """
        
        df = pd.read_sql_query(query, conn)
        
        # Get date ranges for response
        date_query = """
        SELECT 
            MAX(date) as max_date,
            DATE(MAX(date), '-29 days') as last_30_start,
            DATE(MAX(date), '-59 days') as prior_30_start,
            DATE(MAX(date), '-30 days') as prior_30_end
        FROM ads_spend
        """
        date_info = pd.read_sql_query(date_query, conn).iloc[0]
        
        return {
            "query_type": "comparison",
            "period_last": f"{date_info['last_30_start']} to {date_info['max_date']}",
            "period_prior": f"{date_info['prior_30_start']} to {date_info['prior_30_end']}",
            "metrics": df.to_dict('records')
        }
    
    def get_range_metrics(self, conn, start_date, end_date):
        """Get metrics for specific date range"""
        query = """
        SELECT 
            platform,
            COUNT(*) as records,
            ROUND(SUM(spend), 2) as total_spend,
            SUM(conversions) as total_conversions,
            ROUND(
                CASE 
                    WHEN SUM(conversions) > 0 THEN SUM(spend) / SUM(conversions)
                    ELSE NULL 
                END, 2
            ) as cac,
            ROUND(
                CASE 
                    WHEN SUM(spend) > 0 THEN (SUM(conversions) * 100.0) / SUM(spend)
                    ELSE NULL 
                END, 2
            ) as roas,
            ROUND(AVG(spend), 2) as avg_daily_spend,
            ROUND(AVG(conversions), 2) as avg_daily_conversions
        FROM ads_spend
        WHERE date >= ? AND date <= ?
        GROUP BY platform
        ORDER BY platform
        """
        
        df = pd.read_sql_query(query, conn, params=[start_date, end_date])
        
        # Overall summary for the period
        summary_query = """
        SELECT 
            COUNT(*) as total_records,
            ROUND(SUM(spend), 2) as total_spend,
            SUM(conversions) as total_conversions,
            ROUND(
                CASE 
                    WHEN SUM(conversions) > 0 THEN SUM(spend) / SUM(conversions)
                    ELSE NULL 
                END, 2
            ) as overall_cac,
            ROUND(
                CASE 
                    WHEN SUM(spend) > 0 THEN (SUM(conversions) * 100.0) / SUM(spend)
                    ELSE NULL 
                END, 2
            ) as overall_roas
        FROM ads_spend
        WHERE date >= ? AND date <= ?
        """
        
        summary = pd.read_sql_query(summary_query, conn, params=[start_date, end_date]).iloc[0]
        
        return {
            "query_type": "range",
            "period": f"{start_date} to {end_date}",
            "summary": summary.to_dict(),
            "metrics_by_platform": df.to_dict('records')
        }

# Initialize API and Conversational Agent
metrics_api = MetricsAPI()
conversational_agent = ConversationalAgent()

@app.route('/')
def home():
    """API home page"""
    return jsonify({
        "message": "Ads Spend Metrics API",
        "version": "1.0",
        "endpoints": {
            "/metrics": "Get KPI metrics with optional date range",
            "/chat": "Ask questions in natural language about your data",
            "/health": "Health check"
        },
        "usage": {
            "default": "/metrics (returns last 30 vs prior 30 comparison)",
            "date_range": "/metrics?start=2025-01-01&end=2025-01-31",
            "chat": "POST /chat with JSON: {'question': 'What is Meta CAC?'}"
        }
    })

@app.route('/health')
def health():
    """Health check endpoint"""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.execute("SELECT COUNT(*) FROM ads_spend")
        record_count = cursor.fetchone()[0]
        conn.close()
        
        return jsonify({
            "status": "healthy",
            "database": "connected",
            "records": record_count,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500

@app.route('/metrics')
def get_metrics():
    """Main metrics endpoint"""
    try:
        start_date = request.args.get('start')
        end_date = request.args.get('end')
        
        # Get metrics
        result = metrics_api.get_metrics(start_date, end_date)
        
        # Add metadata
        response = {
            "success": True,
            "generated_at": datetime.now().isoformat(),
            "data": result
        }
        
        return jsonify(response)
        
    except ValueError as e:
        return jsonify({
            "success": False,
            "error": "Invalid input",
            "message": str(e),
            "generated_at": datetime.now().isoformat()
        }), 400

    except Exception as e:
        return jsonify({
            "success": False,
            "error": "Internal server error",
            "message": str(e),
            "generated_at": datetime.now().isoformat()
        }), 500

@app.route('/chat', methods=['POST'])
def chat():
    """Conversational AI endpoint for natural language queries"""
    try:
        # Get JSON data from request
        data = request.get_json()

        if not data or 'question' not in data:
            return jsonify({
                "success": False,
                "error": "Missing question",
                "message": "Please provide a 'question' field in JSON body",
                "example": {"question": "What is Meta's CAC in the last 30 days?"},
                "generated_at": datetime.now().isoformat()
            }), 400

        question = data['question'].strip()

        if not question:
            return jsonify({
                "success": False,
                "error": "Empty question",
                "message": "Question cannot be empty",
                "generated_at": datetime.now().isoformat()
            }), 400

        # Process question with conversational agent
        result = conversational_agent.process_question(question)

        # Return result (already includes success flag and formatted response)
        return jsonify(result)

    except Exception as e:
        return jsonify({
            "success": False,
            "error": "Internal server error",
            "message": str(e),
            "question": data.get('question', 'unknown') if 'data' in locals() else 'unknown',
            "generated_at": datetime.now().isoformat()
        }), 500

if __name__ == '__main__':
    # Check if database exists
    if not os.path.exists(DATABASE_PATH):
        print(f"ERROR: Database not found: {DATABASE_PATH}")
        print("   Run 'python scripts/sqlite_ingestion.py' first")
        sys.exit(1)

    print("Starting Ads Spend Metrics API")
    print(f"Database: {DATABASE_PATH}")
    print("Available Endpoints:")
    print("   GET /              - API info")
    print("   GET /health        - Health check")
    print("   GET /metrics       - Default comparison (last 30 vs prior 30)")
    print("   GET /metrics?start=YYYY-MM-DD&end=YYYY-MM-DD - Custom range")
    print("   POST /chat         - Ask questions in natural language (JSON: {'question': 'your question'})")
    print("\nAPI ready at http://localhost:5000")

    app.run(debug=True, host='0.0.0.0', port=5000)
