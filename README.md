# 🤖 AI News Chatbot

An intelligent, AI-powered news assistant that provides real-time news analysis, source comparison, and comprehensive coverage from multiple international news sources.

## ✨ Features

- **🌍 Multi-Source News**: BBC, Reuters, CNN, Al Jazeera, Guardian, Fox News, Sky News, and more
- **🧠 AI-Powered Analysis**: Intelligent news ranking and summarization
- **📊 Source Comparison**: See what different news outlets say about the same topic
- **🔍 Smart Search**: Find news by topic, location, or specific queries
- **💬 Interactive Chat**: Beautiful web interface for easy interaction
- **🚀 Real-Time Updates**: Fresh news with automatic refresh capabilities

## 🎯 What It Can Do

- **Current Events**: Ask about "Pakistan floods", "PTI news", "OIC meeting"
- **International News**: "gaza situation", "ukraine war", "climate change"
- **Business Updates**: "economy updates", "stock market", "inflation"
- **Breaking News**: "latest news", "breaking updates"
- **Specific Topics**: "Tell me about Hangu attack" or "Show me Dawn news"

## 🛠️ Technology Stack

- **Backend**: FastAPI (Python)
- **News Sources**: RSS feeds + NewsAPI integration
- **AI Processing**: Custom ranking algorithms + summarization
- **Frontend**: Modern HTML/CSS/JavaScript with responsive design
- **Deployment**: Ready for production deployment

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- pip package manager

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/YOUR_USERNAME/news-chatbot.git
cd news-chatbot
```

2. **Create virtual environment**
```bash
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**
Create a `.env` file:
```env
NEWSAPI_KEY=your_newsapi_key_here
GPT_API_URL=your_gpt_api_url_here
GPT_API_KEY=your_gpt_api_key_here
```

5. **Run the application**
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

6. **Open your browser**
Navigate to: http://127.0.0.1:8000

## 📱 Usage

1. **Open the web interface** at http://127.0.0.1:8000
2. **Type your question** in the chat box
3. **Get instant news analysis** with source comparisons
4. **Explore different topics** and stay informed

## 🔧 Configuration

### News Sources
The system automatically fetches from multiple international news sources:
- BBC World News
- Reuters World News
- CNN International
- Al Jazeera
- Guardian World
- Fox News World
- Sky News World
- And more...

### Customization
You can modify news sources in `app/services/ingest.py` and adjust ranking algorithms in `app/services/rank.py`.

## 📁 Project Structure

```
news-chatbot/
├── app/
│   ├── services/
│   │   ├── ingest.py      # News fetching and processing
│   │   ├── rank.py        # Article ranking algorithms
│   │   └── summarize.py   # AI summarization
│   └── main.py            # FastAPI application
├── requirements.txt        # Python dependencies
├── README.md              # This file
└── .env                   # Environment variables (create this)
```

## 🌟 Key Features Explained

### **Intelligent News Ranking**
- Context-aware scoring based on query relevance
- Source credibility weighting
- Freshness and relevance optimization

### **Source Comparison Analysis**
- Groups articles by news outlet
- Shows different perspectives on the same topic
- Highlights agreements and disagreements

### **Smart Query Processing**
- Recognizes greetings and positive feedback
- Handles typos and common variations
- Category-based news filtering

## 🚀 Deployment

### Local Development
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Production Deployment
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built with FastAPI and modern Python technologies
- News data from multiple international sources
- AI-powered analysis and ranking algorithms

## 📞 Support

If you have any questions or need help:
- Open an issue on GitHub
- Check the documentation
- Review the code structure

---

**Made with ❤️ for intelligent news consumption** 