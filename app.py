from flask import Flask, render_template, request, jsonify
from textblob import TextBlob
from datetime import datetime
import json
import os
import re
import logging

# Advanced NLP libraries
try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    VADER_AVAILABLE = True
except ImportError:
    VADER_AVAILABLE = False
    
try:
    from transformers import pipeline
    import torch
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

try:
    import nltk
    from nltk.tokenize import word_tokenize, sent_tokenize
    from nltk.corpus import stopwords
    from nltk.stem import WordNetLemmatizer
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False

app = Flask(__name__)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize advanced NLP tools
vader_analyzer = None
huggingface_sentiment = None
lemmatizer = None
stop_words = set()

def initialize_nlp_tools():
    """Initialize advanced NLP tools if available"""
    global vader_analyzer, huggingface_sentiment, lemmatizer, stop_words
    
    # Initialize VADER
    if VADER_AVAILABLE:
        vader_analyzer = SentimentIntensityAnalyzer()
        logger.info("VADER Sentiment Analyzer initialized")
    
    # Initialize Hugging Face sentiment pipeline (fallback to lightweight model)
    if TRANSFORMERS_AVAILABLE:
        try:
            huggingface_sentiment = pipeline(
                "sentiment-analysis", 
                model="cardiffnlp/twitter-roberta-base-sentiment-latest",
                return_all_scores=True
            )
            logger.info("Hugging Face sentiment pipeline initialized")
        except Exception as e:
            logger.warning(f"Could not load Hugging Face model: {e}")
            huggingface_sentiment = None
    
    # Initialize NLTK tools
    if NLTK_AVAILABLE:
        try:
            nltk.download('punkt', quiet=True)
            nltk.download('stopwords', quiet=True)
            nltk.download('wordnet', quiet=True)
            nltk.download('vader_lexicon', quiet=True)
            lemmatizer = WordNetLemmatizer()
            stop_words = set(stopwords.words('english'))
            logger.info("NLTK tools initialized")
        except Exception as e:
            logger.warning(f"Could not initialize NLTK: {e}")

# Initialize NLP tools
initialize_nlp_tools()

# In-memory storage for chat statistics (in production, use a database)
chat_stats = {
    'total_chats': 0,
    'negative_chats': 0,
    'positive_chats': 0,
    'neutral_chats': 0,
    'escalated_chats': []
}

# Enhanced Insurance FAQ knowledge base with better keyword matching
insurance_faq = {
    'policy': {
        'keywords': ['policy', 'policies', 'coverage', 'plan', 'plans', 'benefit', 'benefits', 'premium', 'deductible', 'insure', 'insurance', 'covered', 'cover', 'what', 'details', 'about', 'know', 'information'],
        'responses': [
            "I'd be happy to help you with policy information! We offer several types of insurance:\n\n• **Auto Insurance**: Covers vehicle damage, liability, and medical expenses\n• **Home Insurance**: Protects your property and belongings\n• **Life Insurance**: Provides financial security for your family\n• **Health Insurance**: Covers medical expenses and treatments\n\nWhich type of policy are you interested in learning about?",
            "Our insurance policies provide comprehensive protection with these key features:\n\n• **Flexible Coverage Options**: Choose what matters most to you\n• **Competitive Premiums**: Affordable rates with potential discounts\n• **24/7 Claims Support**: We're here when you need us\n• **Easy Online Management**: Manage your policy anytime\n\nWould you like specific details about any particular coverage?",
            "Here's what you need to know about our policies:\n\n• **Deductibles**: The amount you pay before coverage begins (ranges from $250-$2,500)\n• **Premium**: Your monthly/annual payment to maintain coverage\n• **Coverage Limits**: Maximum amount we'll pay for covered claims\n• **Exclusions**: What's not covered (varies by policy type)\n\nWhat specific aspect would you like me to explain further?"
        ]
    },
    'claims': {
        'keywords': ['claim', 'claims', 'file', 'filing', 'submit', 'process', 'processing', 'accident', 'damage', 'damaged', 'incident', 'report', 'how to'],
        'responses': [
            "Filing a claim is easy! Here's the step-by-step process:\n\n1. **Report Immediately**: Call 1-800-CLAIMS (24/7) or use our mobile app\n2. **Provide Information**: Policy number, date/time, location, description\n3. **Document Everything**: Take photos, get police report if needed\n4. **Schedule Inspection**: We'll arrange for damage assessment\n5. **Receive Payment**: After approval, funds are sent quickly\n\nDo you need to file a claim right now?",
            "Claim processing timeline:\n\n• **Initial Report**: Immediate (24/7 availability)\n• **Claim Assignment**: Within 24 hours\n• **Investigation**: 2-5 business days\n• **Decision**: 3-7 business days after investigation\n• **Payment**: 1-3 business days after approval\n\nFor faster processing, have these ready: policy number, photos, receipts, and any police reports.",
            "Required documents for claims:\n\n• **Auto Claims**: Police report, photos, other driver's info, witness statements\n• **Home Claims**: Photos of damage, receipts for temporary repairs, inventory list\n• **Health Claims**: Medical bills, treatment records, prescription receipts\n• **Life Claims**: Death certificate, policy documents, beneficiary information\n\nWhat type of claim are you filing?"
        ]
    },
    'payment': {
        'keywords': ['payment', 'payments', 'pay', 'bill', 'billing', 'due', 'late', 'installment', 'autopay', 'auto', 'setup', 'how', 'when', 'money', 'cost', 'price'],
        'responses': [
            "Setting up payments is simple! Here are your options:\n\n• **Online**: Log into your account at our website\n• **Mobile App**: Pay on-the-go with our mobile app\n• **Phone**: Call 1-800-PAY-BILL (automated or speak to agent)\n• **Mail**: Send check to address on your bill\n• **AutoPay**: Set up automatic payments (get 5% discount!)\n\nTo set up AutoPay: Log in → Billing → AutoPay Setup → Choose date and payment method. Would you like help with this?",
            "Payment schedule options:\n\n• **Monthly**: Spread costs throughout the year\n• **Quarterly**: Pay every 3 months (small discount)\n• **Semi-Annual**: Pay twice yearly (moderate discount)\n• **Annual**: Pay once yearly (biggest discount - up to 10%)\n\nYour payment due date is shown on your policy documents. Late payments may result in coverage suspension after 30 days.",
            "AutoPay benefits:\n\n• **5% Discount**: Automatic savings on your premium\n• **Never Miss a Payment**: No late fees or coverage gaps\n• **Flexible Dates**: Choose your preferred payment date\n• **Easy Changes**: Modify or cancel anytime online\n\nWould you like me to help you set up AutoPay right now?"
        ]
    },
    'contact': {
        'keywords': ['contact', 'phone', 'call', 'email', 'support', 'help', 'agent', 'speak', 'talk', 'representative', 'customer service', 'number'],
        'responses': [
            "Here's how to reach us:\n\n• **24/7 Claims Hotline**: 1-800-CLAIMS (1-800-252-4671)\n• **Customer Service**: 1-800-INSURANCE (Mon-Fri 8AM-8PM)\n• **Billing Questions**: 1-800-PAY-BILL (24/7 automated)\n• **Email**: support@insurancecompany.com\n• **Live Chat**: Available on our website\n• **Mobile App**: Download for instant access\n\nFor immediate assistance with claims or emergencies, call our 24/7 hotline!",
            "Want to speak with your personal agent?\n\n• **Agent Locator**: Visit our website and enter your ZIP code\n• **Your Policy Documents**: Agent contact info is listed there\n• **Customer Service**: We can connect you with your agent\n\nYour dedicated agent knows your specific coverage and can provide personalized assistance.",
            "Emergency contacts:\n\n• **Claims Emergency**: 1-800-CLAIMS (available 24/7/365)\n• **Roadside Assistance**: 1-800-ROADHELP (if covered)\n• **Medical Emergency**: Always call 911 first, then notify us\n• **Property Emergency**: Secure the area, then call our claims line\n\nSave these numbers in your phone for quick access!"
        ]
    },
    'general': {
        'keywords': ['hello', 'hi', 'hey', 'help', 'thanks', 'thank you', 'goodbye', 'bye', 'start', 'begin', 'assist', 'what can you do'],
        'responses': [
            "Hello! I'm your insurance assistant. I'm here to help you with:\n\n• **Policy Information**: Coverage details, benefits, premiums\n• **Claims Processing**: How to file, status updates, requirements\n• **Payment Options**: Billing, AutoPay setup, payment methods\n• **Contact Information**: Phone numbers, agent details, support\n\nWhat would you like to know about today?",
            "Thanks for contacting us! I'm here to make insurance simple. I can help you:\n\n✓ Understand your coverage\n✓ File or check claim status\n✓ Set up payments\n✓ Find contact information\n✓ Answer general questions\n\nWhat can I help you with?",
            "Thank you for choosing us for your insurance needs! Is there anything else I can help you with today?\n\nRemember, I'm available 24/7 to answer questions about:\n• Policies and coverage\n• Claims and filing\n• Payments and billing\n• Contact information",
            "Goodbye! Thanks for chatting with me today. Remember:\n\n• I'm available 24/7 for questions\n• For emergencies, call 1-800-CLAIMS\n• Download our mobile app for easy access\n• Visit our website for self-service options\n\nHave a great day and stay protected!"
        ]
    },
    'health': {
        'keywords': ['health', 'medical', 'doctor', 'hospital', 'prescription', 'medicine', 'treatment', 'wellness', 'checkup'],
        'responses': [
            "Our Health Insurance plans offer comprehensive medical coverage:\n\n• **Preventive Care**: Annual checkups, vaccinations (100% covered)\n• **Emergency Services**: ER visits, urgent care\n• **Prescription Drugs**: Generic and brand-name medications\n• **Specialist Care**: Referrals to specialists when needed\n• **Mental Health**: Counseling and therapy services\n\nWould you like details about specific health benefits or how to find in-network providers?",
            "Health insurance benefits include:\n\n• **Low Deductibles**: Starting at $500 for individuals\n• **Wide Network**: 50,000+ doctors and hospitals\n• **Telehealth**: Virtual visits with doctors\n• **Wellness Programs**: Gym discounts, health coaching\n• **Maternity Care**: Comprehensive pregnancy coverage\n\nWhat specific health coverage questions do you have?"
        ]
    },
    'auto': {
        'keywords': ['auto', 'car', 'vehicle', 'driving', 'accident', 'collision', 'comprehensive', 'liability', 'roadside'],
        'responses': [
            "Our Auto Insurance provides complete vehicle protection:\n\n• **Liability Coverage**: Protects others if you're at fault\n• **Collision Coverage**: Pays for vehicle damage in accidents\n• **Comprehensive Coverage**: Protects against theft, vandalism, weather\n• **Medical Payments**: Covers injuries regardless of fault\n• **Roadside Assistance**: 24/7 towing, jump starts, tire changes\n\nWant to know about discounts? We offer safe driver, multi-car, and good student discounts!",
            "Auto insurance claim process:\n\n1. **Stay Safe**: Move to safety, check for injuries\n2. **Call Police**: Get official accident report\n3. **Document Scene**: Photos, other driver's info, witnesses\n4. **Call Us**: 1-800-CLAIMS to report immediately\n5. **Get Repairs**: We'll recommend trusted shops\n\nWe handle everything to get you back on the road quickly!"
        ]
    },
    'home': {
        'keywords': ['home', 'house', 'property', 'dwelling', 'fire', 'theft', 'burglary', 'flood', 'roof', 'damage'],
        'responses': [
            "Our Homeowners Insurance protects your most valuable asset:\n\n• **Dwelling Coverage**: Rebuilds your home after covered damage\n• **Personal Property**: Replaces belongings (furniture, electronics, clothes)\n• **Liability Protection**: Covers accidents on your property\n• **Additional Living Expenses**: Pays for hotels if home is uninhabitable\n• **Extended Coverage**: Protection for detached structures\n\nNote: Flood insurance requires separate policy. Would you like information about flood coverage?",
            "Common home insurance claims we cover:\n\n• **Fire Damage**: Full restoration and contents replacement\n• **Theft/Burglary**: Personal property replacement\n• **Weather Damage**: Wind, hail, lightning strikes\n• **Water Damage**: Burst pipes, appliance leaks (not floods)\n• **Liability Claims**: Visitor injuries on your property\n\nPreventive tip: Regular maintenance can prevent many claims!"
        ]
    }
}

def analyze_sentiment(text):
    """Advanced sentiment analysis using multiple methods"""
    sentiment_scores = {}
    
    # Method 1: VADER Sentiment (best for social text and chat)
    if vader_analyzer:
        vader_scores = vader_analyzer.polarity_scores(text)
        sentiment_scores['vader'] = vader_scores
        
        # VADER gives more nuanced results
        compound = vader_scores['compound']
        if compound >= 0.5:
            vader_sentiment = 'positive'
        elif compound <= -0.5:
            vader_sentiment = 'negative'
        else:
            vader_sentiment = 'neutral'
    else:
        vader_sentiment = None
    
    # Method 2: Hugging Face Transformers (most accurate)
    hf_sentiment = None
    if huggingface_sentiment:
        try:
            hf_results = huggingface_sentiment(text)[0]
            # Get the highest scoring sentiment
            hf_sentiment = max(hf_results, key=lambda x: x['score'])['label'].lower()
            if hf_sentiment == 'label_0':
                hf_sentiment = 'negative'
            elif hf_sentiment == 'label_1':
                hf_sentiment = 'neutral'
            elif hf_sentiment == 'label_2':
                hf_sentiment = 'positive'
            sentiment_scores['huggingface'] = hf_results
        except Exception as e:
            logger.warning(f"Hugging Face sentiment analysis failed: {e}")
    
    # Method 3: TextBlob (fallback)
    blob = TextBlob(text)
    polarity = blob.sentiment.polarity
    if polarity > 0.1:
        textblob_sentiment = 'positive'
    elif polarity < -0.1:
        textblob_sentiment = 'negative'
    else:
        textblob_sentiment = 'neutral'
    
    sentiment_scores['textblob'] = {'polarity': polarity, 'subjectivity': blob.sentiment.subjectivity}
    
    # Intelligent sentiment combination (priority: HuggingFace > VADER > TextBlob)
    final_sentiment = hf_sentiment or vader_sentiment or textblob_sentiment
    
    # Enhanced emotion detection for insurance context
    emotion_keywords = {
        'angry': ['angry', 'furious', 'mad', 'pissed', 'rage', 'outraged', 'livid'],
        'frustrated': ['frustrated', 'annoyed', 'irritated', 'fed up', 'sick of'],
        'worried': ['worried', 'concerned', 'anxious', 'nervous', 'scared', 'afraid'],
        'confused': ['confused', 'lost', 'unclear', 'dont understand', "don't get"],
        'satisfied': ['satisfied', 'happy', 'pleased', 'good', 'great', 'excellent'],
        'urgent': ['urgent', 'emergency', 'asap', 'immediately', 'right now', 'quickly']
    }
    
    detected_emotions = []
    text_lower = text.lower()
    for emotion, keywords in emotion_keywords.items():
        if any(keyword in text_lower for keyword in keywords):
            detected_emotions.append(emotion)
    
    # Escalation logic enhancement
    escalation_triggers = [
        'angry', 'frustrated', 'urgent'
    ] + ['terrible', 'worst', 'horrible', 'awful', 'disgusting', 'pathetic']
    
    needs_escalation = (
        final_sentiment == 'negative' or
        any(emotion in detected_emotions for emotion in escalation_triggers) or
        any(trigger in text_lower for trigger in escalation_triggers)
    )
    
    return {
        'sentiment': final_sentiment,
        'confidence': sentiment_scores,
        'emotions': detected_emotions,
        'needs_escalation': needs_escalation,
        'escalation_reason': 'negative_sentiment_detected' if needs_escalation else None
    }

def get_bot_response(user_message):
    """Generate intelligent responses based on user questions"""
    user_message_lower = user_message.lower()
    
    # Auto Insurance Questions
    if any(word in user_message_lower for word in ['auto', 'car', 'vehicle', 'driving']):
        if any(word in user_message_lower for word in ['cover', 'coverage', 'what', 'include']):
            return """**🚗 Auto Insurance Coverage Breakdown:**

**Liability Coverage (Required by Law):**
• **Bodily Injury**: Medical expenses for others you injure ($25,000-$500,000+)
• **Property Damage**: Repairs to other vehicles/property you damage ($10,000-$100,000+)

**Physical Damage Coverage (Optional but Recommended):**
• **Collision**: Repairs to YOUR car from accidents, regardless of fault
• **Comprehensive**: Protection from theft, vandalism, weather, fire, falling objects

**Additional Protections:**
• **Uninsured/Underinsured Motorist**: When other driver has no/insufficient insurance
• **Personal Injury Protection (PIP)**: Your medical expenses, regardless of fault
• **GAP Coverage**: Covers loan balance if car is totaled

**💡 Need More Help?**
• Ask me for specific examples or cost information
• Request detailed breakdown of any coverage type
• Get guidance on choosing the right coverage for you"""
        elif any(word in user_message_lower for word in ['cost', 'price', 'much', 'expensive']):
            return """**💰 Auto Insurance Cost Factors & Ranges:**

**National Average Costs:**
• **Liability Only**: $500-$1,200/year
• **Full Coverage**: $1,200-$2,500/year
• **High-Risk Drivers**: $3,000-$5,000+/year

**What Affects Your Rate:**
• **Age**: Under 25 pay 50-100% more than adults
• **Driving Record**: Clean record vs accidents/tickets (can double rates)
• **Location**: Urban areas cost 20-40% more than rural
• **Car Type**: Sports cars cost 2-3x more than sedans
• **Credit Score**: Poor credit can increase rates 50-100%

**💡 Money-Saving Tips:**
• Shop around (rates vary 50%+ between companies)
• Bundle with home insurance (10-25% discount)
• Maintain continuous coverage
• Take defensive driving courses
• Consider higher deductibles

**Want a personalized quote? Ask me about getting quotes!**"""
        else:
            return """**🚗 Auto Insurance - Complete Guide:**

**What Auto Insurance Covers:**
• Liability (required by law) - protects others if you cause accident
• Collision - repairs your car after accidents
• Comprehensive - protects against theft, vandalism, weather
• Uninsured motorist - when other driver has no insurance

**Average Costs:**
• Liability only: $500-$1,200/year
• Full coverage: $1,200-$2,500/year

**💡 Ask me specifically:**
• "What does auto insurance cover?" - for detailed coverage breakdown
• "How much does car insurance cost?" - for pricing details
• "How do I file an auto claim?" - for claims process

**What would you like to know more about?**"""
    
    # Home Insurance Questions
    elif any(word in user_message_lower for word in ['home', 'house', 'property']):
        return """**🏠 Complete Home Insurance Protection:**

**Dwelling Coverage (Structure):**
• Rebuilds your home after covered damage
• Includes attached structures like garages
• Usually covers replacement cost, not actual cash value

**Personal Property Coverage:**
• Replaces belongings: furniture, electronics, clothing, appliances
• Typically 50-70% of dwelling coverage amount
• Special limits on jewelry, art, electronics (consider riders)

**Liability Protection:**
• Medical bills if someone is injured on your property
• Legal defense if you're sued for property damage
• Covers incidents away from home too

**Additional Living Expenses (ALE):**
• Hotel, rental, restaurant bills if home is uninhabitable
• Usually 10-30% of dwelling coverage

**❌ What's NOT Covered (Need Separate Policies):**
• Floods, earthquakes, sinkholes
• Normal wear and tear, maintenance issues
• Business property (home office equipment)

**💡 Want to know more?** Ask about costs, claims process, or specific coverage details!"""

    # Health Insurance Questions
    elif any(word in user_message_lower for word in ['health', 'medical', 'doctor']):
        return """**🏥 Health Insurance Explained Simply:**

**How It Works:**
1. **Pay Premium**: Monthly payment to keep coverage active
2. **Meet Deductible**: Pay healthcare costs until you reach deductible amount
3. **Insurance Kicks In**: After deductible, you share costs with insurer
4. **Out-of-Pocket Maximum**: Maximum you'll pay in a year

**Key Terms:**
• **Premium**: Monthly payment ($200-$800+ individual)
• **Deductible**: Amount you pay before insurance helps ($500-$8,000)
• **Copay**: Fixed amount for doctor visits ($20-$50)
• **Coinsurance**: Percentage you pay after deductible (10-40%)

**What's Covered 100%:**
• Annual physical exams
• Preventive screenings (mammograms, colonoscopies)
• Vaccinations and immunizations
• Some preventive medications

**Plan Types:**
• **HMO**: Lower cost, need referrals, limited network
• **PPO**: More flexibility, higher cost, larger network
• **EPO**: Network required, no referrals needed

**💡 Questions about enrollment, costs, or specific benefits? Just ask!**"""

    # Claims Questions
    elif any(word in user_message_lower for word in ['claim', 'file', 'accident']):
        return """**📋 Insurance Claims Process - Step by Step:**

**🚨 Immediate Steps (First 24 Hours):**
• **Report immediately** (call our 24/7 claims hotline: 1-800-CLAIM-NOW)
• **Ensure safety** - get medical attention if needed
• **Document everything** - photos, videos, witness information
• **Get police report** (for auto accidents or property crimes)

**📋 Claims Documentation:**
• Take photos from multiple angles
• Keep receipts for additional expenses
• Get witness contact information
• Don't admit fault or make statements beyond facts

**⏱️ What to Expect:**
• **Claim number assigned** within 24 hours
• **Adjuster contact** within 2-3 business days
• **Initial assessment** within 5-7 business days
• **Most claims resolved** within 14-30 days

**💡 Pro Tips:**
• Keep detailed records of all communications
• Ask questions if you don't understand something
• Review settlement offers carefully before accepting

**Need help with a specific type of claim? Ask me about auto, home, or health claims!**"""

    # Quote Questions
    elif any(word in user_message_lower for word in ['quote', 'price', 'cost']):
        return """**💰 Getting Your Insurance Quote - Made Easy:**

**🎯 Information You'll Need:**
• Personal details (age, address, occupation)
• Current insurance information
• Desired coverage levels
• Vehicle/property details (if applicable)

**⏱️ Quote Process:**
• **Online**: 5-10 minutes for most insurance types
• **Phone**: 15-20 minutes with an agent
• **In-person**: 30-45 minutes for comprehensive review

**📅 Quote Validity:**
• Most quotes valid for 30 days
• Rates may change based on underwriting review
• No obligation to purchase

**💡 Getting the Best Rate:**
• Get quotes from 3-5 companies
• Compare identical coverage amounts
• Ask about all available discounts
• Consider bundling multiple policies

**🛡️ Available Quote Types:**
• **Auto Insurance**: Liability, full coverage, commercial
• **Home Insurance**: Homeowners, renters, condo
• **Health Insurance**: Individual, family, group plans
• **Life Insurance**: Term, whole, universal life

**Ready to get started? Tell me what type of quote you need!**"""

    # Deductible Questions
    elif any(word in user_message_lower for word in ['deductible', 'excess']):
        return """**💳 Understanding Deductibles - Complete Guide:**

**What is a Deductible?**
• The amount YOU pay out-of-pocket before insurance coverage begins
• It's per claim for property insurance, per year for health insurance
• Higher deductible = Lower premium (and vice versa)

**Deductible Ranges by Insurance Type:**
• **Auto Insurance**: $250 - $2,500 (most common: $500-$1,000)
• **Home Insurance**: $500 - $5,000 (1-2% of home value is typical)
• **Health Insurance**: $500 - $8,000 (individual), $1,000 - $16,000 (family)

**Real-World Examples:**
• **Auto**: $1,000 deductible, $3,000 repair → You pay $1,000, insurance pays $2,000
• **Health**: $2,000 deductible, $5,000 surgery → You pay $2,000, insurance pays $3,000

**Choosing the Right Deductible:**
• **Higher Deductible ($1,000+)**: Good if you rarely file claims, want lower premiums
• **Lower Deductible ($250-$500)**: Better if you prefer predictable costs

**💡 Pro Tip**: Choose the highest deductible you can comfortably afford in an emergency!

**Questions about deductibles for a specific insurance type? Just ask!**"""

    # Default Response
    else:
        return """**🤖 I'm your AI Insurance Assistant - Here to help with detailed answers!**

I can provide comprehensive, specific information about:

**🚗 Auto Insurance:**
• "What does auto insurance cover?"
• "How much does car insurance cost?"
• "How do I file an auto insurance claim?"

**🏠 Home Insurance:**
• "What does home insurance cover?"
• "What's not covered by homeowners insurance?"
• "How much home insurance do I need?"

**🏥 Health Insurance:**
• "How does health insurance work?"
• "What's the difference between HMO and PPO?"
• "What are health insurance deductibles?"

**📋 Insurance Processes:**
• "How do I file an insurance claim?"
• "How do I get an insurance quote?"
• "What factors affect insurance rates?"

**💰 Cost & Savings:**
• "How much does [type] insurance cost?"
• "What discounts are available?"
• "How can I save money on insurance?"

**🎯 Try asking specific questions like:**
• "What does comprehensive auto coverage include?"
• "How much does home insurance cost in my area?"
• "What's the claims process for health insurance?"

**What would you like to know more about?**"""

def generate_intelligent_response(message, intent, knowledge_base):
    """Generate contextual response using advanced NLP and knowledge base"""
    
    # Get entities and context
    entities = intent.get('entities', {})
    insurance_types = entities.get('insurance_types', [])
    actions = entities.get('actions', [])
    question_type = intent.get('question_type')
    customer_type = intent.get('customer_type', 'general')
    urgency = intent.get('urgency', 'normal')
    
    # For high urgency, prioritize immediate assistance
    if urgency == 'high':
        urgent_response = "🚨 **I understand this is urgent. Let me help you immediately.**\n\n"
    else:
        urgent_response = ""
    
    # Find the best matching knowledge
    best_match = None
    best_score = 0
    processed_message = preprocess_text(message)
    
    for category, questions in knowledge_base.items():
        for question_data in questions:
            question_text = question_data['question']
            keywords = question_data.get('keywords', [])
            
            # Calculate similarity score using multiple factors
            score = calculate_relevance_score(processed_message, question_text, keywords, entities)
            
            if score > best_score:
                best_score = score
                best_match = question_data
    
    # Generate response based on match quality and context
    if best_match and best_score > 0.3:
        base_response = best_match['answer']
        
        # Enhance response based on customer type and urgency
        if customer_type == 'prospective':
            customer_context = "**As someone exploring insurance options**, "
        elif customer_type == 'existing':
            customer_context = "**As an existing customer**, "
        else:
            customer_context = ""
        
        # Add specific details based on detected entities
        additional_info = ""
        if insurance_types:
            additional_info += f"\n\n**📋 Regarding {', '.join(insurance_types).replace('_', ' ').title()} Insurance:**\n"
            additional_info += get_specific_insurance_details(insurance_types[0])
        
        if actions:
            additional_info += f"\n\n**⚡ For {actions[0].replace('_', ' ').title()}:**\n"
            additional_info += get_action_specific_guidance(actions[0])
        
        # Combine all elements
        response = urgent_response + customer_context + base_response + additional_info
        
        # Add helpful next steps
        if urgency == 'high':
            response += "\n\n**🆘 Immediate Next Steps:**\n"
            response += "• 📞 Call our 24/7 hotline: **1-800-HELP-NOW**\n"
            response += "• 📱 Use our mobile app for quick assistance\n"
            response += "• 🏢 Visit your nearest branch if needed"
        else:
            response += "\n\n**💡 Need More Help?**\n"
            response += "• Ask me for specific examples or scenarios\n"
            response += "• Request detailed cost breakdowns\n"
            response += "• Get quotes for your specific situation"
        
    else:
        # Generate contextual fallback response
        response = generate_contextual_fallback(message, intent, entities)
    
    return response

def calculate_relevance_score(user_message, knowledge_question, keywords, entities):
    """Calculate how relevant a knowledge base entry is to the user's question"""
    score = 0
    
    # Basic text similarity
    common_words = set(user_message.split()) & set(knowledge_question.lower().split())
    score += len(common_words) * 0.1
    
    # Keyword matching
    if keywords:
        keyword_matches = sum(1 for keyword in keywords if keyword.lower() in user_message)
        score += keyword_matches * 0.3
    
    # Entity matching bonus
    insurance_types = entities.get('insurance_types', [])
    if insurance_types:
        for ins_type in insurance_types:
            if ins_type in knowledge_question.lower():
                score += 0.4
    
    actions = entities.get('actions', [])
    if actions:
        for action in actions:
            action_words = action.replace('_', ' ').split()
            if any(word in knowledge_question.lower() for word in action_words):
                score += 0.3
    
    return min(score, 1.0)  # Cap at 1.0

def get_specific_insurance_details(insurance_type):
    """Get specific details for an insurance type"""
    details = {
        'auto': """
• **Coverage Types:** Liability, Collision, Comprehensive, Uninsured Motorist
• **Cost Factors:** Driving record, vehicle type, location, age, credit score
• **Available Discounts:** Safe driver (15%), multi-car (25%), good student (10%)
• **Claims Process:** Report immediately, get police report if needed, contact us within 24 hours
• **State Requirements:** Varies by state, minimum liability coverage required
        """,
        'home': """
• **Coverage Types:** Dwelling, Personal Property, Liability, Additional Living Expenses
• **What's Protected:** Structure damage, theft, weather damage, personal liability
• **Common Exclusions:** Floods, earthquakes, normal wear and tear, business property
• **Ways to Save:** Security systems, bundling, higher deductibles, claims-free discounts
• **Replacement Cost:** Choose replacement cost over actual cash value for better protection
        """,
        'health': """
• **Plan Types:** HMO, PPO, EPO, High-Deductible Health Plans with HSA
• **Essential Benefits:** Preventive care, prescription coverage, emergency services
• **Cost Components:** Premium, deductible, copays, coinsurance, out-of-pocket maximum
• **Open Enrollment:** Usually November 1 - December 15 for individual marketplace plans
• **Network Importance:** Stay in-network for lower costs, check provider directories
        """,
        'life': """
• **Types Available:** Term Life (10-30 years), Whole Life, Universal Life, Variable Life
• **Coverage Amount:** Typically 10-12 times your annual income for adequate protection
• **Beneficiaries:** Can name multiple primary and contingent beneficiaries
• **Medical Exam:** May be required depending on coverage amount and age
• **Tax Benefits:** Death benefit generally tax-free to beneficiaries
        """
    }
    return details.get(insurance_type, "📞 **Contact us for specific details about this insurance type.**")

def get_action_specific_guidance(action):
    """Get specific guidance for actions like filing claims, getting quotes, etc."""
    guidance = {
        'file_claim': """
**📋 Step-by-Step Claims Process:**
• **Step 1:** Report immediately (call our 24/7 claims hotline: 1-800-CLAIM-NOW)
• **Step 2:** Document everything (photos, videos, police reports, witness info)
• **Step 3:** Schedule adjuster visit if property damage involved
• **Step 4:** Keep receipts for additional expenses (rentals, hotels, etc.)
• **Step 5:** Review settlement offer and ask questions before accepting
• **⏱️ Timeline:** Most claims processed within 7-14 business days
• **💡 Tip:** Don't delay reporting - some policies have time limits for claims
        """,
        'get_quote': """
**💰 Getting Your Quote:**
• **Info Needed:** Personal details, coverage preferences, current insurance info
• **Time Required:** 5-10 minutes online, 15-20 minutes by phone
• **Quote Validity:** Most quotes valid for 30 days
• **No Obligation:** Getting a quote doesn't commit you to purchase
• **Compare Options:** Get quotes from 3-5 companies for best rates
• **💡 Tip:** Be honest about your information - inaccuracies can void coverage later
        """,
        'change_policy': """
**🔄 Policy Changes Made Easy:**
• **Common Changes:** Add/remove coverage, update address, add drivers/vehicles
• **Effective Date:** Changes usually take effect immediately or at next renewal
• **Cost Impact:** Changes may increase or decrease your premium
• **Required Documentation:** Some changes need verification (license, registration, etc.)
• **💡 Tip:** Review changes annually to ensure you have adequate coverage
        """,
        'cancel': """
**❌ Policy Cancellation Process:**
• **Notice Required:** Typically 30 days advance notice to avoid penalties
• **Refund Policy:** You'll receive prorated refund for unused premium
• **Coverage Gap Risk:** Gap in coverage can increase future rates significantly
• **Better Alternative:** Consider reducing coverage instead of canceling completely
• **💡 Important:** Maintain continuous coverage to avoid rate increases
        """
    }
    return guidance.get(action, "📞 **Contact our customer service team for personalized assistance with this request.**")

def generate_contextual_fallback(message, intent, entities):
    """Generate a helpful fallback response when no good match is found"""
    insurance_types = entities.get('insurance_types', [])
    actions = entities.get('actions', [])
    question_type = intent.get('question_type')
    
    response = "I understand you're asking about "
    
    if insurance_types:
        response += f"**{', '.join(insurance_types).replace('_', ' ').title()} insurance**"
    elif actions:
        response += f"**{actions[0].replace('_', ' ')}**"
    else:
        response += "**insurance services**"
    
    response += ". While I don't have a specific answer to your exact question, I can help you with:\n\n"
    
    # Suggest relevant topics based on detected entities
    suggestions = []
    
    if insurance_types:
        for ins_type in insurance_types:
            suggestions.extend([
                f"✅ **{ins_type.replace('_', ' ').title()} insurance coverage options and benefits**",
                f"💰 **{ins_type.replace('_', ' ').title()} insurance pricing, discounts, and ways to save**",
                f"📋 **How to file a {ins_type.replace('_', ' ')} insurance claim step-by-step**"
            ])
    
    if not suggestions:
        suggestions = [
            "✅ **Getting personalized insurance quotes**",
            "🛡️ **Understanding coverage options and benefits**",
            "📋 **Filing and tracking insurance claims**",
            "⚙️ **Managing and updating your policy**",
            "💰 **Available discounts and money-saving tips**",
            "📞 **Connecting with specialist agents**"
        ]
    
    response += "\n".join(suggestions[:5])  # Limit to 5 suggestions
    
    response += "\n\n**🔗 For questions not covered above:**\n"
    response += "• 📞 **Call us:** 1-800-INSURANCE (24/7 support)\n"
    response += "• 💬 **Ask me:** \"Connect me with a specialist\"\n"
    response += "• 🌐 **Online:** Visit our comprehensive FAQ section\n"
    response += "• 📧 **Secure messaging:** Through your account portal"
    
    if question_type:
        response += f"\n\n💡 **Tip:** Try rephrasing your **{question_type}**-question with more specific details, and I'll do my best to provide exactly what you need!"
    
    response += "\n\n**What specific aspect would you like me to help you with?**"
    
    return response

def preprocess_text(text):
    """Advanced text preprocessing using NLP techniques"""
    if not NLTK_AVAILABLE:
        return text.lower()
    
    # Convert to lowercase and remove special characters
    text = re.sub(r'[^a-zA-Z0-9\s]', '', text.lower())
    
    # Tokenize
    tokens = word_tokenize(text)
    
    # Remove stopwords and lemmatize
    if lemmatizer and stop_words:
        tokens = [lemmatizer.lemmatize(token) for token in tokens if token not in stop_words]
    
    return ' '.join(tokens)

def extract_insurance_entities(text):
    """Extract insurance-related entities and intents using NLP"""
    text_lower = text.lower()
    
    # Enhanced entity recognition
    entities = {
        'insurance_types': [],
        'coverage_types': [],
        'actions': [],
        'urgency_level': 'normal',
        'customer_type': 'general'
    }
    
    # Insurance type detection (more comprehensive)
    insurance_patterns = {
        'auto': ['auto', 'car', 'vehicle', 'driving', 'driver', 'automobile', 'motor', 'collision', 'liability'],
        'home': ['home', 'house', 'property', 'dwelling', 'homeowner', 'residence', 'fire', 'theft', 'burglary'],
        'health': ['health', 'medical', 'healthcare', 'doctor', 'hospital', 'prescription', 'medicine', 'surgery'],
        'life': ['life', 'death', 'beneficiary', 'survivor', 'family protection', 'term', 'whole life'],
        'business': ['business', 'commercial', 'liability', 'workers comp', 'professional'],
        'travel': ['travel', 'trip', 'vacation', 'international', 'abroad']
    }
    
    for ins_type, patterns in insurance_patterns.items():
        if any(pattern in text_lower for pattern in patterns):
            entities['insurance_types'].append(ins_type)
    
    # Coverage type detection
    coverage_patterns = {
        'comprehensive': ['comprehensive', 'full coverage', 'complete'],
        'liability': ['liability', 'third party', 'legal'],
        'collision': ['collision', 'accident', 'crash'],
        'deductible': ['deductible', 'excess', 'out of pocket']
    }
    
    for coverage_type, patterns in coverage_patterns.items():
        if any(pattern in text_lower for pattern in patterns):
            entities['coverage_types'].append(coverage_type)
    
    # Action detection
    action_patterns = {
        'file_claim': ['file claim', 'claim', 'report accident', 'submit claim'],
        'get_quote': ['quote', 'price', 'cost', 'how much', 'estimate'],
        'change_policy': ['change', 'modify', 'update', 'add', 'remove'],
        'cancel': ['cancel', 'stop', 'terminate', 'end'],
        'renew': ['renew', 'renewal', 'extend', 'continue']
    }
    
    for action, patterns in action_patterns.items():
        if any(pattern in text_lower for pattern in patterns):
            entities['actions'].append(action)
    
    # Urgency detection
    urgent_patterns = ['urgent', 'emergency', 'asap', 'immediately', 'right now', 'quickly', 'fast']
    if any(pattern in text_lower for pattern in urgent_patterns):
        entities['urgency_level'] = 'high'
    
    # Customer type detection
    new_customer_patterns = ['new customer', 'thinking about', 'considering', 'looking into']
    existing_customer_patterns = ['my policy', 'current', 'existing', 'already have']
    
    if any(pattern in text_lower for pattern in new_customer_patterns):
        entities['customer_type'] = 'prospective'
    elif any(pattern in text_lower for pattern in existing_customer_patterns):
        entities['customer_type'] = 'existing'
    
    return entities

def analyze_user_intent(message):
    """Enhanced intent analysis using NLP techniques"""
    message_lower = message.lower()
    processed_text = preprocess_text(message)
    entities = extract_insurance_entities(message)
    
    intent = {
        'type': 'general',
        'entities': entities,
        'question_type': None,
        'confidence': 0.5,
        'urgency': entities['urgency_level'],
        'customer_type': entities['customer_type']
    }
    
    # Enhanced question type detection
    question_patterns = {
        'what': ['what is', 'what does', 'what are', 'what if'],
        'how': ['how do', 'how to', 'how much', 'how can', 'how does'],
        'when': ['when do', 'when should', 'when can', 'when is'],
        'where': ['where do', 'where can', 'where is'],
        'why': ['why do', 'why should', 'why is'],
        'which': ['which is', 'which type', 'which plan']
    }
    
    for q_type, patterns in question_patterns.items():
        if any(pattern in message_lower for pattern in patterns):
            intent['question_type'] = q_type
            intent['confidence'] = 0.8
            break
    
    # Intent type classification
    comparison_words = ['vs', 'versus', 'compare', 'difference', 'better', 'which is best']
    process_words = ['how to', 'process', 'steps', 'procedure', 'guide']
    information_words = ['what', 'tell me', 'explain', 'information', 'details']
    
    if any(word in message_lower for word in comparison_words):
        intent['type'] = 'comparison'
        intent['confidence'] = 0.9
    elif any(phrase in message_lower for phrase in process_words):
        intent['type'] = 'process_inquiry'
        intent['confidence'] = 0.9
    elif any(word in message_lower for word in information_words):
        intent['type'] = 'information_request'
        intent['confidence'] = 0.8
    elif entities['actions']:
        intent['type'] = 'action_request'
        intent['confidence'] = 0.9
    
    return intent

def generate_specific_answer(message, intent, knowledge):
    """Generate specific answers to direct questions"""
    entities = intent['entities']
    
    if 'cost' in message or 'price' in message or 'expensive' in message or 'cheap' in message:
        return generate_cost_explanation(entities, knowledge)
    elif 'coverage' in message or 'cover' in message or 'include' in message:
        return generate_coverage_explanation(entities, knowledge)
    elif 'deductible' in message:
        return generate_deductible_explanation(entities)
    elif 'claim' in message:
        return generate_claims_explanation(entities)
    elif 'discount' in message or 'save' in message:
        return generate_discount_explanation(entities, knowledge)
    else:
        return generate_comprehensive_answer(message, entities, knowledge)

def generate_cost_explanation(entities, knowledge):
    """Generate detailed cost explanations"""
    if not entities:
        return """**Insurance Costs - Complete Breakdown:**

**Factors That Affect Your Premium:**
• **Age & Demographics**: Younger drivers pay more for auto, older people pay more for life insurance
• **Risk Profile**: Your driving record, health status, credit score, location
• **Coverage Amount**: Higher limits = higher premiums, but better protection
• **Deductible Choice**: Higher deductible = lower premium (you pay more upfront in claims)

**Typical Cost Ranges:**
• **Auto Insurance**: $800-$2,500/year (varies by state, age, car)
• **Home Insurance**: $1,200-$3,000/year (depends on home value, location)
• **Health Insurance**: $400-$1,500/month (individual plans)
• **Life Insurance**: $20-$100/month for $500k term life (healthy 30-year-old)

**Money-Saving Tips:**
• Bundle multiple policies (auto + home = 10-25% discount)
• Maintain good credit score
• Shop around annually
• Consider higher deductibles
• Take advantage of available discounts

Would you like specific pricing for any particular type of insurance?"""
    
    # Generate entity-specific cost information
    response = "**Cost Information:**\n\n"
    for entity in entities:
        if entity == 'auto_insurance':
            response += """**Auto Insurance Costs:**
• **Liability Only**: $500-$1,200/year
• **Full Coverage**: $1,200-$2,500/year
• **Factors**: Age (under 25 pay 2x more), driving record, car type, location
• **Discounts Available**: Safe driver (10%), multi-car (25%), good student (10%)

"""
        elif entity == 'home_insurance':
            response += """**Home Insurance Costs:**
• **Average Cost**: $1,200-$3,000/year
• **Calculation**: Typically 0.2-0.5% of home value annually
• **Factors**: Home age, location, claims history, coverage amount
• **Cost-Saving Tips**: Higher deductible, security systems, bundling

"""
        elif entity == 'health_insurance':
            response += """**Health Insurance Costs:**
• **Individual Plans**: $400-$1,500/month
• **Family Plans**: $1,200-$4,000/month
• **Employer Plans**: Employee pays 20-30% of premium
• **Cost Components**: Premium + deductible + copays + coinsurance

"""
    
    return response + "\n💡 **Tip**: Get quotes from multiple insurers - prices can vary by 50% or more for identical coverage!"

def generate_coverage_explanation(entities, knowledge):
    """Generate detailed coverage explanations"""
    if not entities:
        return """**Insurance Coverage - What's Protected:**

**Core Coverage Types Across All Insurance:**
• **Liability**: Protects you when you're responsible for damage to others
• **Property**: Covers your own belongings and assets
• **Medical/Health**: Pays for medical expenses and treatments
• **Additional Benefits**: Extra services and emergency assistance

**Coverage Limits Explained:**
• **Per Occurrence**: Maximum paid for single incident
• **Aggregate**: Maximum paid for all claims in policy period
• **Deductible**: Amount you pay before insurance kicks in

**What's Typically NOT Covered:**
• Pre-existing conditions (health)
• Intentional damage
• War and nuclear events
• Normal wear and tear
• Floods (requires separate policy)

**How to Choose Right Coverage:**
• Assess your assets and risks
• Consider worst-case scenarios
• Balance premium costs with protection needs
• Review annually as life changes

Which specific type of coverage would you like detailed information about?"""
    
    response = "**Detailed Coverage Information:**\n\n"
    for entity in entities:
        if entity in knowledge:
            coverage_types = knowledge[entity].get('coverage_types', {})
            response += f"**{entity.replace('_', ' ').title()} Coverage:**\n"
            for coverage, description in coverage_types.items():
                response += f"• **{coverage.replace('_', ' ').title()}**: {description}\n"
            response += "\n"
    
    return response + "\n🔍 **Need More Details?** Ask about specific coverage types, limits, or real-world examples!"

def generate_comprehensive_answer(message, entities, knowledge):
    """Generate comprehensive answers for complex questions"""
    
    # Detect specific topics in the message
    topics = {
        'benefits': ['benefit', 'advantage', 'protection', 'help'],
        'requirements': ['need', 'require', 'must', 'should', 'necessary'],
        'exclusions': ['not cover', 'exclude', 'exception', 'limitation'],
        'claims': ['claim', 'file', 'report', 'damage'],
        'renewal': ['renew', 'renewal', 'expire', 'continue'],
        'cancellation': ['cancel', 'stop', 'terminate', 'end']
    }
    
    detected_topics = []
    for topic, keywords in topics.items():
        if any(keyword in message for keyword in keywords):
            detected_topics.append(topic)
    
    if not detected_topics:
        detected_topics = ['benefits']  # Default to benefits
    
    response = "**Complete Information:**\n\n"
    
    for topic in detected_topics:
        if topic == 'benefits':
            response += generate_benefits_section(entities, knowledge)
        elif topic == 'requirements':
            response += generate_requirements_section(entities)
        elif topic == 'exclusions':
            response += generate_exclusions_section(entities, knowledge)
        elif topic == 'claims':
            response += generate_claims_section(entities)
    
    return response

def generate_benefits_section(entities, knowledge):
    """Generate benefits section"""
    if not entities:
        return """**Key Insurance Benefits:**
• **Financial Protection**: Prevents bankruptcy from major losses
• **Peace of Mind**: Sleep better knowing you're protected
• **Legal Compliance**: Required by law in many cases
• **Credit Protection**: Prevents damage to credit from unpaid bills
• **Family Security**: Protects loved ones' financial future

"""
    
    section = "**Your Benefits:**\n"
    for entity in entities:
        if entity == 'auto_insurance':
            section += """• **Legal Compliance**: Required in most states
• **Financial Protection**: Covers expensive accident costs
• **Rental Car Coverage**: Transportation while car is repaired
• **Roadside Assistance**: 24/7 towing and emergency help

"""
        elif entity == 'health_insurance':
            section += """• **Preventive Care**: Free annual checkups and screenings
• **Emergency Protection**: Prevents medical bankruptcy
• **Prescription Coverage**: Reduced medication costs
• **Network Discounts**: Lower rates at participating providers

"""
    return section

def generate_claims_explanation(entities):
    """Generate detailed claims process explanation"""
    return """**Complete Claims Process Guide:**

**Immediate Steps (First 24 Hours):**
1. **Ensure Safety**: Get to safe location, check for injuries
2. **Call Police**: Required for accidents, theft, major damage
3. **Document Everything**: Photos, videos, witness information
4. **Contact Us**: Call 24/7 claims hotline immediately
5. **Preserve Evidence**: Don't repair until adjuster inspects

**Claims Processing Timeline:**
• **Day 1**: Claim reported and assigned to adjuster
• **Days 2-3**: Adjuster contacts you, schedules inspection
• **Days 4-7**: Investigation and damage assessment
• **Days 8-10**: Settlement offer or additional information request
• **Days 11-14**: Payment issued after agreement

**Required Documentation:**
• **Auto Claims**: Police report, photos, other driver's insurance
• **Home Claims**: Photos of damage, receipts, inventory list
• **Health Claims**: Medical bills, treatment records, receipts

**Tips for Faster Processing:**
• Report immediately (delays can void coverage)
• Provide complete information upfront
• Respond quickly to adjuster requests
• Keep all receipts and documentation
• Follow up if you don't hear back within stated timeframes

**Your Rights During Claims:**
• Right to choose your own repair shop
• Right to independent appraisal if you disagree
• Right to speak with supervisor if unsatisfied
• Right to file complaint with state insurance commissioner

Need help with a specific claim? I can provide step-by-step guidance for your situation."""

def generate_contextual_response(message, knowledge):
    """Generate contextual responses for general inquiries"""
    
    # Detect insurance types mentioned
    mentioned_types = []
    for ins_type, data in knowledge.items():
        if any(keyword in message for keyword in data['keywords']):
            mentioned_types.append(ins_type)
    
    if not mentioned_types:
        return """**I'm here to help with comprehensive insurance information!**

I can provide detailed answers about:

**🚗 Auto Insurance**
• Coverage types and costs
• State requirements and options
• Claims process and tips
• Discounts and savings

**🏠 Home Insurance**
• What's covered and excluded
• Cost factors and estimates
• Claims procedures
• Protection strategies

**🏥 Health Insurance**
• Plan types and networks
• Costs and benefits
• Using your coverage
• Enrollment periods

**💼 Life Insurance**
• Term vs permanent options
• Coverage amount needs
• Application process
• Beneficiary planning

**Ask me anything specific like:**
• "What does auto liability cover?"
• "How much home insurance do I need?"
• "What's the difference between HMO and PPO?"
• "How do I file a claim?"
• "What factors affect my premium?"

What would you like to know more about?"""
    
    # Generate response for mentioned types
    response = f"**Comprehensive {mentioned_types[0].replace('_', ' ').title()} Information:**\n\n"
    
    for ins_type in mentioned_types[:2]:  # Limit to 2 types to avoid overwhelming
        if ins_type in knowledge:
            data = knowledge[ins_type]
            response += f"**{ins_type.replace('_', ' ').title()}:**\n"
            
            if 'coverage_types' in data:
                response += "**Coverage Options:**\n"
                for coverage, desc in list(data['coverage_types'].items())[:3]:
                    response += f"• **{coverage.replace('_', ' ').title()}**: {desc}\n"
                response += "\n"
    
    response += """**Want More Specific Information?** Ask me:
• Detailed cost breakdowns
• Step-by-step processes
• Comparison between options
• Real-world examples
• State-specific requirements

What specific aspect interests you most?"""
    
    return response

def generate_deductible_explanation(entities):
    """Generate detailed deductible explanations"""
    return """**Understanding Deductibles - Complete Guide:**

**What is a Deductible?**
• The amount YOU pay out-of-pocket before insurance coverage begins
• It's per claim for property insurance, per year for health insurance
• Higher deductible = Lower premium (and vice versa)

**Deductible Ranges by Insurance Type:**
• **Auto Insurance**: $250 - $2,500 (most common: $500-$1,000)
• **Home Insurance**: $500 - $5,000 (1-2% of home value is typical)
• **Health Insurance**: $500 - $8,000 (individual), $1,000 - $16,000 (family)

**How Deductibles Work - Real Examples:**
• **Auto**: $1,000 deductible, $3,000 repair → You pay $1,000, insurance pays $2,000
• **Health**: $2,000 deductible, $5,000 surgery → You pay $2,000, insurance pays $3,000

**Choosing the Right Deductible:**
• **Higher Deductible ($1,000+)**: Good if you rarely file claims, want lower premiums
• **Lower Deductible ($250-$500)**: Better if you prefer predictable costs, file claims occasionally

Need help calculating the right deductible for your situation?"""

def generate_discount_explanation(entities, knowledge):
    """Generate detailed discount explanations"""
    return """**Available Insurance Discounts - Save Money Now:**

**Universal Discounts (All Insurance Types):**
• **Multi-Policy Bundle**: 10-25% off when combining auto + home
• **Loyalty Discount**: 5-15% for staying with same company
• **Pay-in-Full**: 5-10% for paying annual premium upfront
• **Paperless/Online**: 2-5% for electronic documents and payments

**Auto Insurance Discounts:**
• **Safe Driver**: 10-20% for clean driving record (3+ years no accidents)
• **Good Student**: 10-25% for students with B average or better
• **Low Mileage**: 5-15% for driving under 7,500 miles/year

Want me to help identify which discounts you might qualify for?"""

def generate_general_response(message, intent, knowledge):
    """Generate general responses for broad inquiries"""
    return """**Welcome to Your Complete Insurance Resource!**

I'm here to provide detailed, personalized answers about all aspects of insurance. Ask me anything specific!

**Examples of what I can help with:**
• "What does comprehensive auto coverage include?"
• "How much life insurance do I need?"
• "What factors affect my car insurance rate?"
• "How do health insurance deductibles work?"

What would you like to explore first?"""

def generate_comparison_response(message, intent, knowledge):
    """Generate comparison responses between different options"""
    return """**I can provide detailed comparisons between:**

• Auto liability vs full coverage
• Term vs whole life insurance  
• HMO vs PPO health plans
• High vs low deductibles

**What specific comparison would you like me to explain in detail?**"""

def generate_process_response(message, intent):
    """Generate detailed process explanations"""
    if 'claim' in message:
        return generate_claims_explanation([])
    else:
        return """**I can walk you through step-by-step processes for:**

• Filing insurance claims
• Shopping for new coverage
• Canceling policies properly
• Understanding policy renewals

**What specific process would you like me to explain?**"""

def generate_requirements_section(entities):
    """Generate requirements section"""
    return """**Insurance Requirements:**
• Legal requirements vary by state
• Lender requirements for loans
• Personal requirements based on assets

"""

def generate_exclusions_section(entities, knowledge):
    """Generate exclusions section"""
    return """**Common Exclusions (What's NOT Covered):**
• Intentional acts and fraud
• War and nuclear events
• Normal wear and tear

"""

def generate_claims_section(entities):
    """Generate claims section"""
    return """**Claims Information:**
• Report immediately
• Document everything
• Cooperate with investigation

"""

@app.route('/')
def index():
    """Render the main chat interface"""
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    """Render the admin dashboard"""
    return render_template('dashboard.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    """Fixed chat handler that uses your detailed responses"""
    try:
        data = request.get_json()
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return jsonify({'error': 'Empty message'}), 400
        
        # Use your existing detailed response function
        bot_response = get_bot_response(user_message)
        
        # Analyze sentiment using your existing function
        sentiment_analysis = analyze_sentiment(user_message)
        sentiment = sentiment_analysis.get('sentiment', 'neutral')
        
        # Update stats
        chat_stats['total_chats'] += 1
        chat_stats[f'{sentiment}_chats'] += 1
        
        # Check for escalation
        escalated = sentiment_analysis.get('needs_escalation', False)
        if escalated:
            chat_stats['escalated_chats'].append({
                'timestamp': datetime.now().isoformat(),
                'user_message': user_message,
                'sentiment': sentiment,
                'bot_response': bot_response
            })
        
        return jsonify({
            'bot_response': bot_response,
            'sentiment': sentiment,
            'escalated': escalated,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        return jsonify({'error': 'Something went wrong. Please try again.'}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get chat statistics for dashboard"""
    return jsonify(chat_stats)

@app.route('/api/reset-stats', methods=['POST'])
def reset_stats():
    """Reset chat statistics"""
    global chat_stats
    chat_stats = {
        'total_chats': 0,
        'negative_chats': 0,
        'positive_chats': 0,
        'neutral_chats': 0,
        'escalated_chats': []
    }
    return jsonify({'message': 'Statistics reset successfully'})

if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    
    # Run the app
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)
