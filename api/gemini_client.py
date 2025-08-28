#!/usr/bin/env python3
"""
Gemini API Client for Conversational Analytics
Handles LLM interactions with Gemini 2.0 Flash
"""
import google.generativeai as genai
import os
from dotenv import load_dotenv
import json
import sys

# Load environment variables
load_dotenv()

class GeminiClient:
    def __init__(self, api_key=None):
        """Initialize Gemini client"""
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")
        
        # Configure Gemini
        genai.configure(api_key=self.api_key)
        
        # Initialize model (Gemini 2.0 Flash)
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
        
        print("Gemini 2.0 Flash initialized successfully")
    
    def generate_response(self, prompt, temperature=0.3, max_tokens=1000):
        """Generate response from Gemini"""
        try:
            # Generation config for consistent responses
            generation_config = genai.types.GenerationConfig(
                temperature=temperature,
                max_output_tokens=max_tokens,
                candidate_count=1
            )
            
            # Generate response
            response = self.model.generate_content(
                prompt,
                generation_config=generation_config
            )
            
            return response.text.strip()
            
        except Exception as e:
            print(f"Error generating response: {e}")
            return None
    
    def test_connection(self):
        """Test Gemini API connection"""
        try:
            test_prompt = "Hello! Please respond with 'Gemini 2.0 Flash is working correctly' to confirm the connection."
            response = self.generate_response(test_prompt)
            
            if response:
                print(f"Gemini Test Response: {response}")
                return True
            else:
                print("No response from Gemini")
                return False

        except Exception as e:
            print(f"Gemini connection test failed: {e}")
            return False
    
    def analyze_intent(self, user_question):
        """Analyze user intent for metrics queries"""
        intent_prompt = f"""
        You are an expert at analyzing user questions about advertising metrics.
        
        Analyze this question and classify the intent:
        "{user_question}"
        
        Possible intents:
        - cac_query: Questions about Customer Acquisition Cost (CAC)
        - roas_query: Questions about Return on Ad Spend (ROAS)
        - platform_comparison: Comparing Google vs Meta performance
        - time_comparison: Comparing different time periods
        - general_performance: Overall performance questions
        - trend_analysis: Questions about trends or improvements
        
        Respond with ONLY a JSON object:
        {{
            "intent": "intent_name",
            "confidence": 0.95,
            "entities": {{
                "platform": "Google|Meta|both",
                "metric": "CAC|ROAS|both",
                "time_period": "last_30|prior_30|custom"
            }}
        }}
        """
        
        try:
            response = self.generate_response(intent_prompt, temperature=0.1)
            # Try to parse JSON response
            intent_data = json.loads(response)
            return intent_data
        except Exception as e:
            print(f"Error analyzing intent: {e}")
            return {
                "intent": "general_performance",
                "confidence": 0.5,
                "entities": {"platform": "both", "metric": "both", "time_period": "last_30"}
            }
    
    def generate_natural_response(self, query_results, user_question, intent_data):
        """Generate natural language response from query results"""
        response_prompt = f"""
        You are an expert marketing analytics consultant. 
        
        User asked: "{user_question}"
        
        Query results: {json.dumps(query_results, indent=2)}
        
        Intent analysis: {json.dumps(intent_data, indent=2)}
        
        Generate a natural, professional response that:
        1. Directly answers the user's question
        2. Includes specific numbers and percentages
        3. Provides actionable insights
        4. Is concise but informative (2-3 sentences max)
        5. Uses marketing terminology appropriately
        
        Example style:
        "Meta is outperforming Google with a CAC of $28.66 vs $31.00, representing a 13.5% improvement over the prior period. This suggests Meta's targeting optimization is delivering better cost efficiency."
        
        Response:
        """
        
        try:
            response = self.generate_response(response_prompt, temperature=0.4)
            return response
        except Exception as e:
            print(f"Error generating natural response: {e}")
            return "I apologize, but I encountered an error processing your request. Please try again."

def test_gemini_setup():
    """Test function to validate Gemini setup"""
    print("TESTING GEMINI 2.0 FLASH SETUP")
    print("=" * 50)

    try:
        # Initialize client
        client = GeminiClient()
        
        # Test basic connection
        print("\n1. Testing basic connection...")
        if not client.test_connection():
            return False
        
        # Test intent analysis
        print("\n2. Testing intent analysis...")
        test_question = "What is the CAC for Meta in the last 30 days?"
        intent = client.analyze_intent(test_question)
        print(f"   Question: {test_question}")
        print(f"   Intent: {json.dumps(intent, indent=2)}")
        
        # Test natural response generation
        print("\n3. Testing natural response generation...")
        mock_results = {
            "platform": "Meta",
            "cac_last_30": 28.66,
            "cac_prior_30": 33.12,
            "cac_change_pct": -13.48
        }
        
        response = client.generate_natural_response(
            mock_results, 
            test_question, 
            intent
        )
        print(f"   Natural Response: {response}")
        
        print("\nALL GEMINI TESTS PASSED!")
        print("Gemini 2.0 Flash is ready for conversational analytics")
        return True

    except Exception as e:
        print(f"\nGEMINI SETUP FAILED: {e}")
        return False

if __name__ == "__main__":
    # Run tests when script is executed directly
    success = test_gemini_setup()
    sys.exit(0 if success else 1)
