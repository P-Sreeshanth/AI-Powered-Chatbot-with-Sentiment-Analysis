# AI-Powered Customer Service Chatbot with Sentiment Analysis

A comprehensive customer service chatbot designed specifically for insurance companies, featuring real-time sentiment analysis, escalation management, and administrative dashboard.

## 🚀 Features

- **Intelligent Chat Interface**: Responds to common insurance queries about policies, claims, payments, and general inquiries
- **Real-time Sentiment Analysis**: Uses TextBlob to analyze customer sentiment (positive, neutral, negative)
- **Automatic Escalation**: Flags and logs conversations with negative sentiment for human review
- **Admin Dashboard**: Comprehensive analytics including chat statistics, sentiment distribution, and escalated conversations
- **Responsive Design**: Works seamlessly on desktop and mobile devices
- **Real-time Updates**: Dashboard automatically refreshes with live data

## 🛠️ Tech Stack

- **Backend**: Python Flask
- **Sentiment Analysis**: TextBlob
- **Frontend**: HTML, CSS, JavaScript
- **Charts**: Chart.js
- **Deployment**: Render
- **Icons**: Font Awesome

## 📁 Project Structure

```
AI-Powered-Chatbot-with-Sentiment-Analysis/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── render.yaml           # Render deployment configuration
├── README.md             # Project documentation
├── templates/
│   ├── index.html        # Main chat interface
│   └── dashboard.html    # Admin dashboard
└── static/
    ├── style.css         # Chat interface styles
    ├── dashboard.css     # Dashboard styles
    ├── script.js         # Chat functionality
    └── dashboard.js      # Dashboard functionality
```

## 🚀 Local Development

### Prerequisites
- Python 3.9 or higher
- pip (Python package installer)

### Setup Instructions

1. **Clone the repository**:
```bash
git clone https://github.com/P-Sreeshanth/AI-Powered-Chatbot-with-Sentiment-Analysis.git
cd AI-Powered-Chatbot-with-Sentiment-Analysis
```

2. **Create a virtual environment** (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Download TextBlob corpora** (required for sentiment analysis):
```bash
python -m textblob.download_corpora
```

5. **Run the application**:
```bash
python app.py
```

6. **Access the application**:
- Chat Interface: http://localhost:5000
- Admin Dashboard: http://localhost:5000/dashboard

## 🌐 Deployment to Render

### Step 1: Prepare Your Repository

1. **Push to GitHub**:
```bash
git add .
git commit -m "Initial commit: Insurance chatbot with sentiment analysis"
git push origin main
```

### Step 2: Deploy on Render

1. **Sign up/Login to Render**: Go to [render.com](https://render.com)

2. **Create a New Service**:
   - Click "New +" → "Web Service"
   - Connect your GitHub repository
   - Select your repository: `AI-Powered-Chatbot-with-Sentiment-Analysis`

3. **Configure Deployment**:
   - **Name**: `insurance-chatbot` (or your preferred name)
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn --bind 0.0.0.0:$PORT app:app`

4. **Environment Variables** (if needed):
   - No additional environment variables required for basic setup

5. **Deploy**: Click "Create Web Service"

### Step 3: Post-Deployment Setup

After deployment, Render will automatically:
- Install dependencies from `requirements.txt`
- Start the application using Gunicorn
- Provide you with a live URL (e.g., `https://your-app-name.onrender.com`)

## 📊 Dashboard Features

The admin dashboard provides comprehensive insights:

- **Statistics Cards**: Total conversations, sentiment breakdown
- **Sentiment Distribution Chart**: Visual representation of customer sentiment
- **Chat Volume Chart**: Conversation trends over time
- **Escalated Conversations**: Detailed view of flagged negative interactions
- **Real-time Metrics**: Escalation rate, customer satisfaction, response accuracy

## 🤖 Chatbot Capabilities

The chatbot can handle queries about:

### Policy Information
- Coverage details and benefits
- Premium calculations
- Deductible information
- Policy terms and conditions

### Claims Processing
- How to file claims
- Required documentation
- Processing timelines
- Accident procedures

### Payment & Billing
- Payment methods and options
- Due dates and late fees
- Payment plans and autopay
- Billing inquiries

### General Support
- Contact information
- Agent assistance
- Emergency procedures
- General help and guidance

## 🔧 Customization

### Adding New FAQ Categories
Edit the `insurance_faq` dictionary in `app.py`:

```python
insurance_faq['new_category'] = {
    'keywords': ['keyword1', 'keyword2'],
    'responses': ['Response 1', 'Response 2']
}
```

### Modifying Sentiment Thresholds
Adjust sentiment analysis in the `analyze_sentiment()` function:

```python
def analyze_sentiment(text):
    blob = TextBlob(text)
    polarity = blob.sentiment.polarity
    
    if polarity > 0.2:  # Adjust threshold
        return 'positive'
    elif polarity < -0.2:  # Adjust threshold
        return 'negative'
    else:
        return 'neutral'
```

### Styling Customization
- Modify `static/style.css` for chat interface styling
- Modify `static/dashboard.css` for dashboard styling
- Both files include CSS custom properties for easy theme changes

## 🔒 Security Considerations

For production deployment:

1. **Environment Variables**: Store sensitive data in environment variables
2. **HTTPS**: Render provides HTTPS by default
3. **Input Validation**: The app includes basic input validation
4. **Rate Limiting**: Consider implementing rate limiting for production use
5. **Database**: Replace in-memory storage with a proper database for production

## 🐛 Troubleshooting

### Common Issues:

1. **TextBlob Import Error**:
```bash
python -m textblob.download_corpora
```

2. **Port Issues on Render**:
- Ensure your app uses `os.environ.get('PORT', 5000)`
- Check that the start command in render.yaml is correct

3. **Static Files Not Loading**:
- Verify file paths in templates
- Check that static files are in the correct directory structure

## 📈 Performance Optimization

- **Caching**: Implement Redis caching for frequently accessed data
- **Database**: Use PostgreSQL for persistent data storage
- **CDN**: Use a CDN for static assets in production
- **Monitoring**: Implement application monitoring and logging

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Commit changes: `git commit -m 'Add feature'`
4. Push to branch: `git push origin feature-name`
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 📞 Support

For support and questions:
- Create an issue on GitHub
- Check the troubleshooting section
- Review the deployment logs on Render

## 🎯 Future Enhancements

- **Machine Learning**: Integrate more advanced NLP models
- **Multi-language Support**: Add support for multiple languages
- **Voice Integration**: Add voice chat capabilities
- **Advanced Analytics**: More detailed reporting and analytics
- **CRM Integration**: Connect with existing CRM systems
- **Mobile App**: Native mobile application development

---

Built with ❤️ for insurance companies to provide better customer service through AI-powered automation.
