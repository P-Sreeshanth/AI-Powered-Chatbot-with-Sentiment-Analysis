#!/usr/bin/env python3
"""
🚀 Gemini AI Insurance Chatbot - Advanced AI Assistant
Powered by Google Gemini AI for intelligent conversations
With Indian Currency (₹) and Sentiment Analysis
"""

from flask import Flask, render_template, request, jsonify
import json
import os
from datetime import datetime
from textblob import TextBlob
import sqlite3
import google.generativeai as genai

app = Flask(__name__)

class GeminiInsuranceBot:
    def __init__(self):
        self.session_data = {}
        self.init_database()
        self.init_gemini()
        self.insurance_context = self.load_insurance_context()
    
    def init_gemini(self):
        """Initialize Gemini AI"""
        # Your Gemini API key
        api_key = "AIzaSyDOc_jL3fMrPhVn032p9lF63NDWWrAO0-0"
        
        try:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash')
            print("🤖 Gemini AI initialized successfully!")
        except Exception as e:
            print(f"⚠️ Gemini initialization error: {e}")
            self.model = None
    
    def init_database(self):
        """Initialize SQLite database for storing conversations and sentiment analysis"""
        conn = sqlite3.connect('insurance_chat.db')
        cursor = conn.cursor()
        
        # Create conversations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                user_message TEXT,
                bot_response TEXT,
                intent TEXT,
                sentiment_score REAL,
                sentiment_label TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create analytics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE,
                total_conversations INTEGER,
                avg_sentiment REAL,
                top_intent TEXT,
                satisfaction_score REAL
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def analyze_sentiment(self, text):
        """Analyze sentiment of user message"""
        blob = TextBlob(text)
        sentiment_score = blob.sentiment.polarity
        
        if sentiment_score > 0.1:
            sentiment_label = "Positive"
        elif sentiment_score < -0.1:
            sentiment_label = "Negative"
        else:
            sentiment_label = "Neutral"
            
        return sentiment_score, sentiment_label
    
    def save_conversation(self, session_id, user_message, bot_response, intent, sentiment_score, sentiment_label):
        """Save conversation to database"""
        conn = sqlite3.connect('insurance_chat.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO conversations 
            (session_id, user_message, bot_response, intent, sentiment_score, sentiment_label)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (session_id, user_message, bot_response, intent, sentiment_score, sentiment_label))
        
        conn.commit()
        conn.close()
    
    def load_insurance_context(self):
        """Load comprehensive insurance knowledge for Gemini"""
        return """
You are an expert Insurance Assistant for the Indian market. You provide helpful, accurate information about:

**AUTO INSURANCE (Indian Market):**
- Liability Coverage: ₹2.1L-₹8.3L typical limits
- Comprehensive Coverage: ₹8,300-₹83,000 deductibles
- Average Costs: ₹33,000-₹67,000 (liability only), ₹1,25,000-₹2,10,000 (full coverage)
- Factors: Age, vehicle type, location, driving record, credit score

**HOME INSURANCE (Indian Market):**
- Dwelling Coverage: Full replacement cost
- Personal Property: 50-70% of dwelling coverage
- Liability: ₹8.3L-₹41.5L recommended
- Average Costs: ₹1,00,000-₹1,67,000 annually
- Money-saving tips: Higher deductibles, security systems, bundling

**HEALTH INSURANCE (Indian Market):**
- Individual Plans: ₹33,000-₹58,000 annually
- Family Plans: ₹1,00,000-₹1,67,000 annually
- Plan Types: HMO (lower cost), PPO (more flexibility), EPO, HDHP
- Key Terms: Deductible, copay, coinsurance, out-of-pocket maximum

**LIFE INSURANCE (Indian Market):**
- Term Life: ₹16,600-₹41,500/year for ₹2.1Cr coverage
- Whole Life: ₹1,66,000-₹4,15,000+/year for same coverage
- Rule of Thumb: 5-10x annual income
- Example: ₹5L salary → ₹25L-₹50L coverage recommended

**CLAIMS PROCESS:**
- Auto: Document scene, contact insurer within 24-48hrs, adjuster visit
- Home: Secure property, document damage, contact insurer ASAP
- Timelines: Simple claims 1-2 weeks, complex 30-90 days

Always use Indian Rupees (₹) for pricing. Be helpful, conversational, and provide specific actionable advice. Use emojis appropriately to make responses engaging.
"""
    
    def process_message_with_gemini(self, message, session_id="default"):
        """Process user message using Gemini AI"""
        try:
            # Check if model is initialized
            if not self.model:
                print("❌ Gemini model not initialized - using fallback")
                return self.fallback_response(message, session_id)
            
            # Create conversation context
            conversation_prompt = f"""
You are a professional insurance advisor providing clear, direct answers. Be helpful and concise.

IMPORTANT RULES:
- Keep responses brief and professional (2-3 sentences max)
- NO emojis - maintain professional tone
- Give clear, direct answers
- Use Indian Rupees (₹) for pricing
- Ask relevant follow-up questions when appropriate
- Be conversational but professional

Insurance Context: {self.insurance_context}

User: {message}

Provide a clear, professional response without emojis:"""
            
            # Get response from Gemini
            response = self.model.generate_content(conversation_prompt)
            bot_response = response.text
            
            print(f"✅ Gemini AI Response Generated Successfully!")
            
            # Analyze sentiment
            sentiment_score, sentiment_label = self.analyze_sentiment(message)
            
            # Determine intent (simplified for Gemini)
            intent = self.detect_simple_intent(message.lower())
            
            # Store context
            if session_id not in self.session_data:
                self.session_data[session_id] = {"context": [], "user_data": {}}
            
            self.session_data[session_id]["context"].append({
                "user_message": message,
                "bot_response": bot_response,
                "intent": intent,
                "sentiment_score": sentiment_score,
                "sentiment_label": sentiment_label,
                "timestamp": datetime.now().isoformat()
            })
            
            # Save to database
            self.save_conversation(session_id, message, bot_response, intent, sentiment_score, sentiment_label)
            
            return {
                "response": bot_response,
                "intent": intent,
                "sentiment_score": sentiment_score,
                "sentiment_label": sentiment_label,
                "session_id": session_id,
                "powered_by": "Gemini AI"
            }
            
        except Exception as e:
            print(f"Gemini API Error: {e}")
            # Fallback to basic response
            return self.fallback_response(message, session_id)
    
    def detect_simple_intent(self, message):
        """Simple intent detection for analytics"""
        if any(word in message for word in ["auto", "car", "vehicle", "driving"]):
            return "auto_insurance"
        elif any(word in message for word in ["home", "house", "property"]):
            return "home_insurance"
        elif any(word in message for word in ["health", "medical", "doctor"]):
            return "health_insurance"
        elif any(word in message for word in ["life", "death", "term", "whole"]):
            return "life_insurance"
        elif any(word in message for word in ["claim", "accident", "file"]):
            return "claims_process"
        elif any(word in message for word in ["cost", "price", "how much"]):
            return "cost_inquiry"
        else:
            return "general_inquiry"
    
    def fallback_response(self, message, session_id):
        """Fallback response when Gemini API fails"""
        sentiment_score, sentiment_label = self.analyze_sentiment(message)
        intent = self.detect_simple_intent(message.lower())
        
        fallback_text = """I'm experiencing a temporary connection issue, but I can still provide basic insurance information.

Auto insurance typically costs ₹1,25,000-₹2,10,000 annually for comprehensive coverage. Home insurance ranges from ₹1,00,000-₹1,67,000 per year. Health insurance plans are available from ₹33,000-₹58,000 for individual coverage.

What specific insurance information do you need?"""

        self.save_conversation(session_id, message, fallback_text, intent, sentiment_score, sentiment_label)
        
        return {
            "response": fallback_text,
            "intent": intent,
            "sentiment_score": sentiment_score,
            "sentiment_label": sentiment_label,
            "session_id": session_id,
            "powered_by": "Fallback System (Gemini AI temporarily unavailable)"
        }

# Flask Routes
@app.route('/')
def index():
    return render_template('dialogflow_chat.html')

@app.route('/admin')
def admin_dashboard():
    return render_template('admin_dashboard.html')

@app.route('/api/analytics')
def get_analytics():
    """Get analytics data for admin dashboard"""
    conn = sqlite3.connect('insurance_chat.db')
    cursor = conn.cursor()
    
    # Total conversations
    cursor.execute('SELECT COUNT(*) FROM conversations')
    total_conversations = cursor.fetchone()[0]
    
    # Average sentiment
    cursor.execute('SELECT AVG(sentiment_score) FROM conversations')
    avg_sentiment_result = cursor.fetchone()[0]
    avg_sentiment = round(avg_sentiment_result, 3) if avg_sentiment_result else 0
    
    # Sentiment distribution
    cursor.execute('''
        SELECT sentiment_label, COUNT(*) 
        FROM conversations 
        GROUP BY sentiment_label
    ''')
    sentiment_distribution = dict(cursor.fetchall())
    
    # Top intents
    cursor.execute('''
        SELECT intent, COUNT(*) as count 
        FROM conversations 
        GROUP BY intent 
        ORDER BY count DESC 
        LIMIT 5
    ''')
    top_intents = cursor.fetchall()
    
    # Recent conversations
    cursor.execute('''
        SELECT user_message, bot_response, sentiment_label, timestamp 
        FROM conversations 
        ORDER BY timestamp DESC 
        LIMIT 10
    ''')
    recent_conversations = cursor.fetchall()
    
    # Daily conversation counts
    cursor.execute('''
        SELECT DATE(timestamp) as date, COUNT(*) as count,
               AVG(sentiment_score) as avg_sentiment
        FROM conversations 
        WHERE timestamp >= datetime('now', '-7 days')
        GROUP BY DATE(timestamp)
        ORDER BY date
    ''')
    daily_stats = cursor.fetchall()
    
    conn.close()
    
    return jsonify({
        'total_conversations': total_conversations,
        'avg_sentiment': avg_sentiment,
        'sentiment_distribution': sentiment_distribution,
        'top_intents': top_intents,
        'recent_conversations': recent_conversations,
        'daily_stats': daily_stats
    })

@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()
    message = data.get('message', '')
    session_id = data.get('session_id', 'default')
    
    # Process message through Gemini AI
    result = bot.process_message_with_gemini(message, session_id)
    
    return jsonify(result)

# Create bot instance
bot = GeminiInsuranceBot()

if __name__ == '__main__':
    print("🚀 Starting Gemini AI Insurance Chatbot...")
    print("🤖 Powered by Google Gemini AI")
    print("🌐 Open your browser to: http://localhost:5000")
    print("💰 Indian Currency (₹) pricing included!")
    print("📊 Admin Dashboard: http://localhost:5000/admin")
    print("")
    print("🔑 Don't forget to set your GEMINI_API_KEY!")
    print("   Get it from: https://makersuite.google.com/app/apikey")
    app.run(debug=True, port=5000, host='0.0.0.0')
