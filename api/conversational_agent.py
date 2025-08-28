#!/usr/bin/env python3
"""
Conversational Analytics Agent
Combines Gemini LLM with predefined queries for natural language analytics
"""
import sqlite3
import pandas as pd
import json
import os
from datetime import datetime
from gemini_client import GeminiClient

class ConversationalAgent:
    def __init__(self, db_path='data/warehouse.db'):
        """Initialize conversational agent"""
        self.db_path = db_path
        self.gemini = GeminiClient()
        
        # Predefined queries for common intents
        self.query_templates = {
            "cac_last_30": """
                SELECT platform, cac_last_30, cac_prior_30, cac_change_pct
                FROM (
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
                            ROUND(CASE WHEN SUM(conversions) > 0 THEN SUM(spend) / SUM(conversions) END, 2) as cac_last_30
                        FROM ads_spend, date_ranges
                        WHERE date >= date_ranges.last_30_start
                        GROUP BY platform
                    ),
                    prior_30_days AS (
                        SELECT 
                            platform,
                            ROUND(CASE WHEN SUM(conversions) > 0 THEN SUM(spend) / SUM(conversions) END, 2) as cac_prior_30
                        FROM ads_spend, date_ranges
                        WHERE date >= date_ranges.prior_30_start AND date <= date_ranges.prior_30_end
                        GROUP BY platform
                    )
                    SELECT 
                        l.platform,
                        l.cac_last_30,
                        p.cac_prior_30,
                        ROUND(CASE WHEN p.cac_prior_30 > 0 THEN ((l.cac_last_30 - p.cac_prior_30) / p.cac_prior_30) * 100 END, 2) as cac_change_pct
                    FROM last_30_days l
                    LEFT JOIN prior_30_days p ON l.platform = p.platform
                )
            """,
            
            "roas_last_30": """
                SELECT platform, roas_last_30, roas_prior_30, roas_change_pct
                FROM (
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
                            ROUND(CASE WHEN SUM(spend) > 0 THEN (SUM(conversions) * 100.0) / SUM(spend) END, 2) as roas_last_30
                        FROM ads_spend, date_ranges
                        WHERE date >= date_ranges.last_30_start
                        GROUP BY platform
                    ),
                    prior_30_days AS (
                        SELECT 
                            platform,
                            ROUND(CASE WHEN SUM(spend) > 0 THEN (SUM(conversions) * 100.0) / SUM(spend) END, 2) as roas_prior_30
                        FROM ads_spend, date_ranges
                        WHERE date >= date_ranges.prior_30_start AND date <= date_ranges.prior_30_end
                        GROUP BY platform
                    )
                    SELECT 
                        l.platform,
                        l.roas_last_30,
                        p.roas_prior_30,
                        ROUND(CASE WHEN p.roas_prior_30 > 0 THEN ((l.roas_last_30 - p.roas_prior_30) / p.roas_prior_30) * 100 END, 2) as roas_change_pct
                    FROM last_30_days l
                    LEFT JOIN prior_30_days p ON l.platform = p.platform
                )
            """,
            
            "platform_comparison": """
                SELECT 
                    platform,
                    cac_last_30,
                    roas_last_30,
                    spend_last_30,
                    cac_change_pct,
                    roas_change_pct
                FROM (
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
                            ROUND(CASE WHEN SUM(conversions) > 0 THEN SUM(spend) / SUM(conversions) END, 2) as cac_last_30,
                            ROUND(CASE WHEN SUM(spend) > 0 THEN (SUM(conversions) * 100.0) / SUM(spend) END, 2) as roas_last_30
                        FROM ads_spend, date_ranges
                        WHERE date >= date_ranges.last_30_start
                        GROUP BY platform
                    ),
                    prior_30_days AS (
                        SELECT 
                            platform,
                            ROUND(CASE WHEN SUM(conversions) > 0 THEN SUM(spend) / SUM(conversions) END, 2) as cac_prior_30,
                            ROUND(CASE WHEN SUM(spend) > 0 THEN (SUM(conversions) * 100.0) / SUM(spend) END, 2) as roas_prior_30
                        FROM ads_spend, date_ranges
                        WHERE date >= date_ranges.prior_30_start AND date <= date_ranges.prior_30_end
                        GROUP BY platform
                    )
                    SELECT 
                        l.platform,
                        l.cac_last_30,
                        l.roas_last_30,
                        ROUND(l.spend_last_30, 2) as spend_last_30,
                        ROUND(CASE WHEN p.cac_prior_30 > 0 THEN ((l.cac_last_30 - p.cac_prior_30) / p.cac_prior_30) * 100 END, 2) as cac_change_pct,
                        ROUND(CASE WHEN p.roas_prior_30 > 0 THEN ((l.roas_last_30 - p.roas_prior_30) / p.roas_prior_30) * 100 END, 2) as roas_change_pct
                    FROM last_30_days l
                    LEFT JOIN prior_30_days p ON l.platform = p.platform
                    ORDER BY l.platform
                )
            """
        }
        
        # Intent keywords for simple mapping
        self.intent_keywords = {
            "cac_query": ["cac", "customer acquisition cost", "cost per conversion", "acquisition cost"],
            "roas_query": ["roas", "return on ad spend", "return", "roi"],
            "platform_comparison": ["compare", "vs", "versus", "better", "best", "google vs meta", "meta vs google"],
            "meta_specific": ["meta", "facebook"],
            "google_specific": ["google", "adwords"],
            "performance": ["performance", "how is", "doing", "results"]
        }
        
        print("Conversational Agent initialized")
    
    def get_connection(self):
        """Get database connection"""
        return sqlite3.connect(self.db_path)
    
    def detect_intent_simple(self, question):
        """Simple keyword-based intent detection"""
        question_lower = question.lower()
        
        # Check for platform-specific queries
        platform = "both"
        if any(keyword in question_lower for keyword in self.intent_keywords["meta_specific"]):
            platform = "Meta"
        elif any(keyword in question_lower for keyword in self.intent_keywords["google_specific"]):
            platform = "Google"
        
        # Check for metric type
        if any(keyword in question_lower for keyword in self.intent_keywords["cac_query"]):
            return {"intent": "cac_query", "platform": platform, "confidence": 0.9}
        elif any(keyword in question_lower for keyword in self.intent_keywords["roas_query"]):
            return {"intent": "roas_query", "platform": platform, "confidence": 0.9}
        elif any(keyword in question_lower for keyword in self.intent_keywords["platform_comparison"]):
            return {"intent": "platform_comparison", "platform": "both", "confidence": 0.9}
        else:
            return {"intent": "platform_comparison", "platform": "both", "confidence": 0.7}
    
    def execute_query(self, intent_data):
        """Execute appropriate query based on intent"""
        try:
            conn = self.get_connection()
            
            intent = intent_data["intent"]
            platform = intent_data.get("platform", "both")
            
            # Select appropriate query
            if intent == "cac_query":
                query = self.query_templates["cac_last_30"]
            elif intent == "roas_query":
                query = self.query_templates["roas_last_30"]
            else:
                query = self.query_templates["platform_comparison"]
            
            # Execute query
            df = pd.read_sql_query(query, conn)
            conn.close()
            
            # Filter by platform if specific
            if platform != "both" and platform in ["Meta", "Google"]:
                df = df[df['platform'] == platform]
            
            return df.to_dict('records')
            
        except Exception as e:
            print(f"Error executing query: {e}")
            return []
    
    def process_question(self, question):
        """Main method to process user questions"""
        try:
            print(f"Processing: {question}")

            # 1. Detect intent (simple keyword-based for reliability)
            intent_data = self.detect_intent_simple(question)
            print(f"Intent: {intent_data}")

            # 2. Execute appropriate query
            query_results = self.execute_query(intent_data)
            print(f"Query results: {len(query_results)} records")
            
            # 3. Generate natural language response
            if query_results:
                response = self.gemini.generate_natural_response(
                    query_results, 
                    question, 
                    intent_data
                )
            else:
                response = "I couldn't find data to answer your question. Please try asking about CAC, ROAS, or platform comparisons."
            
            return {
                "success": True,
                "question": question,
                "intent": intent_data,
                "data": query_results,
                "response": response,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"Error processing question: {e}")
            return {
                "success": False,
                "question": question,
                "error": str(e),
                "response": "I encountered an error processing your question. Please try again.",
                "timestamp": datetime.now().isoformat()
            }

def test_conversational_agent():
    """Test the conversational agent"""
    print("TESTING CONVERSATIONAL AGENT")
    print("=" * 50)

    agent = ConversationalAgent()

    # Test questions
    test_questions = [
        "What is the CAC for Meta in the last 30 days?",
        "How is Google's ROAS performing?",
        "Compare Google vs Meta performance",
        "Which platform has better ROAS?",
        "What's Meta's customer acquisition cost?"
    ]
    
    for i, question in enumerate(test_questions, 1):
        print(f"\n{i}. Testing: {question}")
        print("-" * 40)
        
        result = agent.process_question(question)
        
        if result["success"]:
            print(f"Response: {result['response']}")
        else:
            print(f"Error: {result['error']}")

    print("\nCONVERSATIONAL AGENT TESTING COMPLETE!")

if __name__ == "__main__":
    test_conversational_agent()
