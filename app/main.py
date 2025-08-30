## Removed duplicate CATEGORY_KEYWORDS assignments for flood and encounter
import feedparser
import httpx

COURT_FEEDS = [
	"https://www.dawn.com/rss",
	"https://www.geo.tv/rss",
	"https://www.thenews.com.pk/rss",
	"https://arynews.tv/en/feed/"
]

def fetch_court_rss():
	articles = []
	for url in COURT_FEEDS:
		try:
			resp = httpx.get(url, timeout=5)
			feed = feedparser.parse(resp.content)
			for entry in feed.entries:
				if any(word in entry.title.lower() or word in getattr(entry, 'summary', '').lower() for word in ["court", "judge", "legal", "verdict", "hearing", "case", "judgment", "petition", "bench", "law"]):
					articles.append({
						"title": entry.title,
						"summary": getattr(entry, 'summary', ''),
						"link": entry.link
					})
		except Exception as e:
			print(f"Error fetching {url}: {e}")
			continue
	return articles
import httpx
import os

CATEGORY_KEYWORDS = {
	"politics": ["politics", "government", "minister", "assembly", "parliament", "senate", "political party", "election", "cabinet", "pm", "prime minister", "president", "mna"],
	"court": ["court", "judge", "hearing", "case", "supreme court", "high court", "judiciary", "legal", "justice", "trial", "verdict", "bail", "arrest warrant", "petition", "bench", "law"],
	"fia": ["fia", "federal investigation agency", "fia pakistan", "fia investigation", "fia arrest", "fia corruption", "fia cyber crime", "fia press release", "fia raid", "fia operation", "fia scam", "fia news", "fia update"],
	"ccd": ["ccd", "cyber crime", "cyber crime division", "digital crime", "fia cyber wing", "cyber crime case", "cyber crime arrest", "fia operation", "fia raid", "cyber crime encounter", "fia encounter"],
	"nab": ["nab", "national accountability bureau", "nab pakistan", "nab investigation", "nab arrest", "nab corruption", "nab press release", "nab raid", "nab operation", "nab scam", "nab news", "nab update"],
	"isi": ["isi", "inter services intelligence", "isi pakistan", "isi operation", "isi news", "isi update"],
	"police": ["police", "police raid", "police operation", "police arrest", "police corruption", "police news", "police update", "police encounter", "police case"],
	"health": ["health", "hospital", "doctor", "medical", "medicine", "healthcare", "covid", "vaccine", "health news", "health update"],
	"education": ["education", "school", "college", "university", "teacher", "student", "exam", "result", "education news", "education update"],
	"flood": [
		"flood", "rain", "monsoon", "urban flooding", "disaster", "NDMA", "rescue", "evacuation", "river", "water", "dam", "weather", "storm", "emergency", "Sindh", "Punjab", "Karachi", "flood situation", "flash flood", "flood alert"
	],
	"encounter": [
		"encounter", "raid", "operation", "arrest", "shootout", "FIA operation", "FIA raid", "FIA arrest", "FIA case", "police encounter", "police raid", "police operation", "police shootout"
	],
}

def detect_category(query: str):
	query_lower = query.lower()
	for category, keywords in CATEGORY_KEYWORDS.items():
		if any(word in query_lower for word in keywords):
			return category
	return "general"

async def fetch_news_by_category(category: str):
	api_key = os.getenv("NEWSAPI_KEY")
	url = f"https://newsapi.org/v2/everything?q={category}&language=en&pageSize=5&apiKey={api_key}"
	async with httpx.AsyncClient() as client:
		resp = await client.get(url)
		if resp.status_code != 200:
			return []
		data = resp.json()
		return data.get("articles", [])
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Optional
import os
from dotenv import load_dotenv
from app.services.ingest import NewsIngestor
from app.services.rank import rank_articles
from app.services.summarize import summarize_answer
import difflib
import httpx
import json
import re

load_dotenv()
app = FastAPI(title="News Chatbot")

news_ingestor = NewsIngestor()


class QueryRequest(BaseModel):
	query: str
	max_results: int = 5
	summarize: bool = True

class Article(BaseModel):
    title: str
    source: str
    link: str = ""
    date: str  # ISO format date string


@app.get("/health")
async def health():
	return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
async def index():
	return """
	<!doctype html>
	<html>
	<head>
		<meta charset="utf-8" />
		<meta name="viewport" content="width=device-width, initial-scale=1" />
		<title>News Chatbot</title>
		<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
		<style>
			* {
				margin: 0;
				padding: 0;
				box-sizing: border-box;
			}
			
			body {
				font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
				background: linear-gradient(135deg, #D2B48C 0%, #8B4513 100%);
				min-height: 100vh;
				padding: 20px;
				color: #3E2723;
			}
			
			.container {
				max-width: 900px;
				margin: 0 auto;
				background: rgba(255, 248, 220, 0.95);
				backdrop-filter: blur(10px);
				border-radius: 24px;
				box-shadow: 0 20px 40px rgba(139, 69, 19, 0.2);
				overflow: hidden;
				border: 1px solid rgba(210, 180, 140, 0.3);
			}
			
			.header {
				background: linear-gradient(135deg, #8B4513 0%, #654321 100%);
				color: #FFF8DC;
				padding: 40px 30px;
				text-align: center;
				position: relative;
				overflow: hidden;
			}
			
			.header::before {
				content: '';
				position: absolute;
				top: -50%;
				left: -50%;
				width: 200%;
				height: 200%;
				background: radial-gradient(circle, rgba(255, 248, 220, 0.1) 0%, transparent 70%);
				animation: float 6s ease-in-out infinite;
			}
			
			@keyframes float {
				0%, 100% { transform: translateY(0px) rotate(0deg); }
				50% { transform: translateY(-20px) rotate(180deg); }
			}
			
			.header h1 {
				font-size: 2.5rem;
				font-weight: 700;
				margin-bottom: 8px;
				position: relative;
				z-index: 1;
			}
			
			.header p {
				font-size: 1.1rem;
				opacity: 0.9;
				font-weight: 300;
				position: relative;
				z-index: 1;
			}
			
			.content {
				padding: 30px;
			}
			
			#messages {
				background: #F5F5DC;
				border: 2px solid #DEB887;
				border-radius: 16px;
				padding: 20px;
				min-height: 300px;
				max-height: 500px;
				overflow-y: auto;
				margin-bottom: 20px;
				box-shadow: inset 0 2px 4px rgba(139, 69, 19, 0.1);
			}
			
			.msg {
				margin: 16px 0;
				padding: 16px 20px;
				border-radius: 12px;
				position: relative;
				animation: slideIn 0.3s ease-out;
				max-width: 85%;
			}
			
			@keyframes slideIn {
				from { opacity: 0; transform: translateY(10px); }
				to { opacity: 1; transform: translateY(0); }
			}
			
			.user {
				background: linear-gradient(135deg, #8B4513 0%, #654321 100%);
				color: #FFF8DC;
				margin-left: auto;
				box-shadow: 0 4px 12px rgba(139, 69, 19, 0.3);
			}
			
			.bot {
				background: linear-gradient(135deg, #D2B48C 0%, #BC8F8F 100%);
				color: #3E2723;
				margin-right: auto;
				box-shadow: 0 4px 12px rgba(210, 180, 140, 0.4);
			}
			
			.msg::before {
				content: '';
				position: absolute;
				top: 50%;
				transform: translateY(-50%);
				width: 0;
				height: 0;
				border: 8px solid transparent;
			}
			
			.user::before {
				right: -16px;
				border-left-color: #654321;
			}
			
			.bot::before {
				left: -16px;
				border-right-color: #BC8F8F;
			}
			
			.input-section {
				display: flex;
				gap: 12px;
				align-items: center;
			}
			
			#q {
				flex: 1;
				padding: 16px 20px;
				border: 2px solid #DEB887;
				border-radius: 12px;
				font-size: 16px;
				font-family: inherit;
				transition: all 0.3s ease;
				background: #FFF8DC;
				color: #3E2723;
			}
			
			#q:focus {
				outline: none;
				border-color: #8B4513;
				box-shadow: 0 0 0 3px rgba(139, 69, 19, 0.1);
				transform: translateY(-2px);
			}
			
			.ask-btn {
				background: linear-gradient(135deg, #CD853F 0%, #8B4513 100%);
				color: #FFF8DC;
				border: none;
				padding: 16px 24px;
				border-radius: 12px;
				font-size: 16px;
				font-weight: 600;
				cursor: pointer;
				transition: all 0.3s ease;
				box-shadow: 0 4px 12px rgba(139, 69, 19, 0.3);
			}
			
			.ask-btn:hover {
				transform: translateY(-2px);
				box-shadow: 0 6px 20px rgba(139, 69, 19, 0.4);
			}
			
			.ask-btn:active {
				transform: translateY(0);
			}
			
			.loading {
				display: none;
				text-align: center;
				padding: 20px;
				color: #8B4513;
			}
			
			.spinner {
				display: inline-block;
				width: 20px;
				height: 20px;
				border: 3px solid #DEB887;
				border-radius: 50%;
				border-top-color: #8B4513;
				animation: spin 1s ease-in-out infinite;
				margin-right: 8px;
			}
			
			@keyframes spin {
				to { transform: rotate(360deg); }
			}
			
			.empty-state {
				text-align: center;
				padding: 40px 20px;
				color: #8B4513;
			}
			
			.empty-state svg {
				width: 64px;
				height: 64px;
				margin-bottom: 16px;
				opacity: 0.5;
			}
			
			@media (max-width: 768px) {
				.container { margin: 10px; border-radius: 16px; }
				.header { padding: 30px 20px; }
				.header h1 { font-size: 2rem; }
				.content { padding: 20px; }
				.input-section { flex-direction: column; }
				.ask-btn { width: 100%; }
			}
		</style>
	</head>
	<body>
		<div class="container">
			<div class="header">
				<h1>🤖 News Chatbot</h1>
				<p>Your AI-powered news companion. Ask me anything about current events!</p>
			</div>
			
			<div class="content">
				<div id="messages">
					<div class="empty-state">
						<svg fill="currentColor" viewBox="0="0 20 20">
							<path fill-rule="evenodd" d="M18 10c0 3.866-3.582 7-8 7a8.841 8.841 0 01-4.083-.98L2 17l1.338-3.123C2.493 12.767 2 11.434 2 10c0-3.866 3.582-7 8-7s8 3.134 8 7zM7 9H5v2h2V9zm8 0h-2v2h2V9zM9 9h2v2H9V9z" clip-rule="evenodd"></path>
						</svg>
						<p>Start a conversation by asking about any topic or current event</p>
					</div>
				</div>
				
				<div class="loading" id="loading">
					<div class="spinner"></div>
					<span>Analyzing news and crafting your answer...</span>
				</div>
				
				<div class="input-section">
					<input id="q" placeholder="Ask about a topic, event, or current news..." />
					<button class="ask-btn" onclick="send()">Ask Question</button>
				</div>
			</div>
		</div>
		
		<script>
		async function send() {
			const q = document.getElementById('q').value.trim();
			if (!q) return;
			
			// Show loading state
			document.getElementById('loading').style.display = 'block';
			
			// Add user message
			add('user', q);
			document.getElementById('q').value = '';
			
			try {
				const res = await fetch('/api/query', { 
					method: 'POST', 
					headers: { 'Content-Type': 'application/json' }, 
					body: JSON.stringify({ query: q }) 
				});
				const data = await res.json();
				add('bot', data.answer || JSON.stringify(data));
			} catch (error) {
				add('bot', 'Sorry, I encountered an error. Please try again.');
			} finally {
				// Hide loading state
				document.getElementById('loading').style.display = 'none';
			}
		}
		
		function add(who, text) {
			// Remove empty state if it exists
			const emptyState = document.querySelector('.empty-state');
			if (emptyState) {
				emptyState.remove();
			}
			
			const el = document.createElement('div');
			el.className = 'msg ' + who;
			el.textContent = (who === 'bot' ? '🤖 ' : '👤 ') + text;
			document.getElementById('messages').appendChild(el);
			
			// Scroll to bottom
			document.getElementById('messages').scrollTop = document.getElementById('messages').scrollHeight;
		}
		
		// Allow Enter key to send message
		document.getElementById('q').addEventListener('keypress', function(e) {
			if (e.key === 'Enter') {
				send();
			}
		});
		</script>
	</body>
	</html>
	"""


@app.get("/api/articles")
async def get_articles():
	articles = await news_ingestor.get_articles()
	return {"count": len(articles), "articles": articles}


@app.get("/api/articles/simple")
async def get_articles_simple():
	"""Get a simple list of article titles for debugging"""
	articles = await news_ingestor.get_articles()
	return {
		"count": len(articles), 
		"articles": [
			{
				"title": a["title"], 
				"source": a.get("source", "Unknown"),
				"link": a.get("link", "")
			} 
			for a in articles[:20]  # Show first 20 articles
		]
	}

@app.post("/api/refresh")
async def force_refresh_articles():
	"""Force refresh all news articles"""
	articles = await news_ingestor.force_refresh()
	return {
		"message": "Articles refreshed successfully",
		"count": len(articles)
	}


def clean_html(text: str) -> str:
    """Remove HTML tags from text."""
    return re.sub(r'<[^>]+>', '', text)

async def fetch_newsapi_summary(query: str, max_results: int = 5) -> str:
    api_key = os.getenv("NEWSAPI_KEY")
    if not api_key:
        return "No NewsAPI key configured."
    url = f"https://newsapi.org/v2/everything?q={query}&language=en&pageSize={max_results}&apiKey={api_key}"
    async with httpx.AsyncClient() as client:
        resp = await client.get(url)
        if resp.status_code != 200:
            return "Could not fetch news from NewsAPI."
        data = resp.json()
        articles = data.get("articles", [])
        if not articles:
            return "No recent news articles directly answer your question. Please consult official sources or legal news for details."
        # Build a conversational summary from article descriptions, with clickable links and no images
        summary_lines = []
        for a in articles:
            title = clean_html(a.get('title',''))
            desc = clean_html(a.get('description',''))
            source = a.get('source',{}).get('name','Unknown')
            url = a.get('url','')
            if desc:
                line = f"[{source}: {desc}]({url})" if url else f"{source}: {desc}"
            else:
                line = f"[{source}: {title}]({url})" if url else f"{source}: {title}"
            summary_lines.append(line)
        summary = (
            "Here's what recent news sources say about your query:\n\n" +
            "\n".join(summary_lines) +
            "\n\nIf you need more details, click the links above or consult official sources."
        )
        return summary

async def summarize_with_gpt(text: str) -> str:
    """Summarize text using GPT or any LLM API endpoint configured via environment variable."""
    gpt_api_url = os.getenv("GPT_API_URL")
    gpt_api_key = os.getenv("GPT_API_KEY")
    if not gpt_api_url or not gpt_api_key:
        return text  # Fallback: return original text if no GPT config
    headers = {
        "Authorization": f"Bearer {gpt_api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "prompt": f"Summarize the following news in a concise, human-like way for a chatbot user.\n\n{text}",
        "max_tokens": 256
    }
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(gpt_api_url, headers=headers, data=json.dumps(payload))
            if resp.status_code == 200:
                result = resp.json()
                # Adjust parsing based on your LLM API response format
                summary = result.get("summary") or (result.get("choices") and result["choices"][0].get("text"))
                if summary:
                    return summary.strip()
    except Exception:
        pass
    return text  # Fallback: return original text

def extract_entities(query: str) -> list:
	"""Extract meaningful entities (acronyms, organizations, names) from the query, ignoring common words."""
	stopwords = set([
		# ...existing stopwords...
		'about', 'want', 'know', 'latest', 'news', 'update', 'tell', 'give', 'show', 'find', 'info', 'information',
		'the', 'and', 'or', 'but', 'with', 'for', 'on', 'in', 'to', 'of', 'by', 'from', 'at', 'as', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'it', 'this', 'that', 'these', 'those', 'a', 'an', 'so', 'do', 'does', 'did', 'can', 'could', 'should', 'would', 'will', 'shall', 'may', 'might', 'must', 'have', 'has', 'had', 'if', 'then', 'else', 'when', 'where', 'which', 'who', 'whom', 'whose', 'how', 'why', 'what', 'such', 'more', 'most', 'some', 'any', 'all', 'each', 'every', 'other', 'another', 'much', 'many', 'own', 'same', 'different', 'new', 'old', 'good', 'bad', 'great', 'best', 'better', 'worse', 'least', 'few', 'several', 'first', 'last', 'next', 'previous', 'current', 'recent', 'today', 'yesterday', 'tomorrow', 'now', 'here', 'there', 'over', 'under', 'again', 'once', 'never', 'always', 'sometimes', 'often', 'usually', 'rarely', 'maybe', 'perhaps', 'just', 'even', 'still', 'already', 'yet', 'soon', 'early', 'late', 'before', 'after', 'during', 'while', 'until', 'since', 'because', 'though', 'although', 'unless', 'except', 'besides', 'despite', 'toward', 'against', 'among', 'between', 'within', 'without', 'through', 'across', 'around', 'above', 'below', 'near', 'far', 'away', 'close', 'along', 'following', 'including', 'regarding', 'concerning', 'according', 'thanks', 'please', 'hi', 'hello', 'hey', 'salam', 'salaam', 'assalamualaikum', 'asalamu', 'alaikum', 'ducky', 'bhai'
	])
	# Extract words/acronyms, ignore stopwords, only keep likely entities (acronyms, capitalized, or >3 chars)
	words = re.findall(r'\b[A-Z]{2,}\b|\b[A-Za-z]{3,}\b', query)
	# Only keep if not a stopword and not a random word (e.g. ducky, bhai)
	entities = [w.lower() for w in words if w.lower() not in stopwords and not w.isdigit()]
	# If no valid entities, return empty list
	return [e for e in entities if len(e) > 2 and not e in stopwords]


@app.post("/api/query")
async def query_news(req: QueryRequest):
	# Check for greetings FIRST (before category detection)
	query_lower = req.query.strip().lower()
	greeting_terms = {
		"hi", "hello", "hey", "hy", "salam", "salaam", "assalamualaikum", "asalamu alaikum",
		"hi there", "hello there", "hey there", "hy there", "good morning", "good afternoon", "good evening"
	}
	if query_lower in greeting_terms:
		return {
			"answer": "Hi there! 👋 I'm your AI news assistant. How can I help you?",
			"sources": []
		}
	
	# Check for positive feedback (including common typos)
	positive_feedback = {
		"perfect", "excellent", "great", "good", "awesome", "amazing", "wonderful", "fantastic", 
		"brilliant", "outstanding", "superb", "terrific", "marvelous", "splendid", "fabulous",
		"very good", "so good", "really good", "absolutely perfect", "exactly", "spot on",
		"thumbs up", "👍", "👏", "🎉", "🎯", "💯", "fire", "lit", "on point"
	}
	
	# Check exact match first
	if query_lower in positive_feedback:
		return {
			"answer": "Thank you! 😊 I'm glad I could help! Is there anything else you'd like to know about current events or news?",
			"sources": []
		}
	
	# Check for common typos and similar words
	typo_variations = {
		"perfact": "perfect", "perfct": "perfect", "perfec": "perfect",
		"excelent": "excellent", "excelent": "excellent",
		"awesom": "awesome", "awsome": "awesome",
		"amazng": "amazing", "amazig": "amazing",
		"wonderful": "wonderful", "wonderfull": "wonderful",
		"fantastc": "fantastic", "fantstic": "fantastic"
	}
	
	# Check if query is a typo variation
	for typo, correct in typo_variations.items():
		if query_lower == typo:
			return {
				"answer": "Thank you! 😊 I'm glad I could help! Is there anything else you'd like to know about current events or news?",
				"sources": []
			}
	
	# Check if query contains positive words (partial matching)
	for positive_word in positive_feedback:
		if positive_word in query_lower:
			return {
				"answer": "Thank you! 😊 I'm glad I could help! Is there anything else you'd like to know about current events or news?",
				"sources": []
			}
	
	# Detect category from query AFTER greeting check
	category = detect_category(req.query)
	# Special handling for flood and encounter queries
	if category == "flood":
		# Use our enhanced news ingestor for flood news instead of RSS feeds
		articles = await news_ingestor.get_articles()
		flood_articles = []
		for article in articles:
			title_lower = (article.get('title') or '').lower()
			summary_lower = (article.get('summary') or '').lower()
			text_blob = title_lower + " " + summary_lower
			# Check for flood-related keywords
			if any(word in text_blob for word in CATEGORY_KEYWORDS["flood"]):
				flood_articles.append(article)
		
		if flood_articles:
			formatted = []
			for a in flood_articles[:5]:
				formatted.append(f"**{a['title']}** ({a.get('source', 'Unknown')})\n{a.get('summary', 'No summary available')}\n[Read more]({a.get('link', '#')})\n")
			answer = "Latest flood news:\n\n" + "\n\n".join(formatted)
			return {"answer": answer}
		else:
			return {"answer": "No recent flood news found. For official updates, visit NDMA or major news sites."}

	if category == "encounter":
		# Use our enhanced news ingestor for encounter news instead of RSS feeds
		articles = await news_ingestor.get_articles()
		encounter_articles = []
		for article in articles:
			title_lower = (article.get('title') or '').lower()
			summary_lower = (article.get('summary') or '').lower()
			text_blob = title_lower + " " + summary_lower
			# Check for encounter-related keywords
			if any(word in text_blob for word in CATEGORY_KEYWORDS["encounter"]):
				encounter_articles.append(article)
		
		if encounter_articles:
			formatted = []
			for a in encounter_articles[:5]:
				formatted.append(f"**{a['title']}** ({a.get('source', 'Unknown')})\n{a.get('summary', 'No summary available')}\n[Read more]({a.get('link', '#')})\n")
			answer = "Latest encounter news:\n\n" + "\n\n".join(formatted)
			return {"answer": answer}
		else:
			return {"answer": "No recent encounter news found. For official updates, check FIA, police, or major news sites."}
	# Use our enhanced news ingestor system instead of NewsAPI
	articles = await news_ingestor.get_articles()
	ranked = rank_articles(req.query, articles, top_k=req.max_results)
	
	if ranked:
		if req.summarize:
			try:
				answer = await summarize_answer(req.query, ranked)
			except Exception as e:
				# Fallback to simple format if summarize fails
				bullets = []
				for a in ranked:
					bullets.append(f"• {a['title']} ({a.get('source','')})")
				answer = f"📰 News on: {req.query.title()}\n\n" + "\n".join(bullets)
		else:
			bullets = []
			for a in ranked:
				bullets.append(f"• {a['title']} ({a.get('source','')})")
			answer = f"📰 News on: {req.query.title()}\n\n" + "\n".join(bullets)
		
		return {"answer": answer, "sources": [{"title": a["title"], "link": a.get("link"), "source": a.get("source")} for a in ranked]}
	
	# If no ranked articles, try partial matching
	partial_matches = []
	query_words = req.query.lower().split()
	for article in articles:
		title_lower = (article.get('title') or '').lower()
		summary_lower = (article.get('summary') or '').lower()
		text_blob = title_lower + " " + summary_lower
		matches = sum(1 for word in query_words if word in text_blob)
		if matches >= 1:  # At least one word matches
			partial_matches.append(article)
	
	# If still nothing, try explicit keyword filter for important terms
	if not partial_matches:
		# For CCD queries, be more specific about cyber crime terms
		if any(term in query_lower for term in ['ccd', 'cyber', 'digital crime', 'fia cyber']):
			cyber_keywords = {"ccd", "cyber", "digital", "crime", "fia", "encounter", "raid", "arrest", "investigation", "scam", "fraud", "hacking", "online", "internet"}
			for article in articles:
				title_lower = (article.get('title') or '').lower()
				summary_lower = (article.get('summary') or '').lower()
				text_blob = title_lower + " " + summary_lower
				# Must have at least 2 cyber-related keywords to be relevant
				keyword_matches = sum(1 for k in cyber_keywords if k in text_blob)
				if keyword_matches >= 2:
					partial_matches.append(article)
			
			# If still no CCD articles found, return the special CCD message
			if not partial_matches:
				return {
					"answer": "🔍 No recent CCD (Cyber Crime Division) encounter news found. The CCD is FIA Pakistan's cyber crime wing that investigates:\n\n• Online fraud and scams\n• Digital financial crimes\n• Cyber harassment\n• Internet-based crimes\n• Digital evidence collection\n\nFor official CCD updates, visit the FIA website or contact their cyber crime helpline.",
					"sources": []
				}
		else:
			# For other queries, use general keywords
			keywords = {"ccd", "fia", "nab", "isi", "police", "court", "cyber", "crime"}
			for article in articles:
				title_lower = (article.get('title') or '').lower()
				summary_lower = (article.get('summary') or '').lower()
				if any(k in title_lower or k in summary_lower for k in keywords):
					partial_matches.append(article)
	
	# Show partial matches if we found any
	if partial_matches:
		bullets = []
		for a in partial_matches[:5]:
			bullets.append(f"• {a['title']} ({a.get('source','')})")
		answer = f"📰 I found some related articles about '{req.query}':\n\n" + "\n".join(bullets)
		return {
			"answer": answer,
			"sources": [{"title": a["title"], "link": a.get("link"), "source": a.get("source")} for a in partial_matches[:5]]
		}
	

	
	# For 'court', use local RSS feeds first
		if category == "court":
			local_articles = fetch_court_rss()
			if local_articles:
				formatted = []
				for a in local_articles[:5]:
					formatted.append(f"**{a['title']}**\n{a['summary']}\n[Read more]({a['link']})\n")
				answer = "Latest local court news:\n\n" + "\n\n".join(formatted)
				return {"answer": answer}
			# If no local RSS, try broad NewsAPI terms
			broad_terms = [
				"court", "legal", "judiciary", "verdict", "trial", "petition", "bench", "law", "arrest warrant", "bail", "case", "hearing", "judgment", "proceedings", "supreme court", "high court"
			]
		else:
			broad_terms = CATEGORY_KEYWORDS[category]
		for alt in broad_terms:
			articles = await fetch_news_by_category(alt)
			if articles:
				category = alt
				break
	if not articles:
		# Fallback explanations for major agencies/sectors
		fallback_explanations = {
			"ccd": "No recent news found for CCD. The Cyber Crime Division (CCD) is a wing of FIA Pakistan responsible for investigating digital and cyber crimes. For official updates, visit the FIA website or contact their helpline.",
			"fia": "No recent news found for FIA. The Federal Investigation Agency (FIA) is Pakistan's top law enforcement agency for federal crimes, including cyber crime, immigration, and anti-corruption. For official updates, visit the FIA website.",
			"nab": "No recent news found for NAB. The National Accountability Bureau (NAB) is Pakistan's anti-corruption agency responsible for investigating financial crimes and corruption. For official updates, visit the NAB website.",
			"isi": "No recent news found for ISI. The Inter Services Intelligence (ISI) is Pakistan's premier intelligence agency. For official updates, refer to official government sources.",
			"police": "No recent news found for Police. Pakistan Police is responsible for law enforcement and public safety across provinces. For official updates, visit your provincial police website.",
			"health": "No recent news found for Health. For official health updates, visit the Ministry of National Health Services website.",
			"education": "No recent news found for Education. For official education updates, visit the Ministry of Education website or your local education board.",
			"court": "No recent news found for Court. Pakistan's judiciary includes the Supreme Court, High Courts, and lower courts, responsible for legal proceedings, verdicts, and justice. For official updates, visit the Supreme Court or your local court's website.",
			"general": "No recent general news found. Please try asking about a specific topic or check major news sites for updates."
		}
		# For 'general', try broader terms before fallback
		if category == "general":
			for alt in ["Pakistan news", "latest news", "breaking news", "top stories", "headlines"]:
				articles = await fetch_news_by_category(alt)
				if articles:
					formatted = []
					for a in articles[:5]:
						title = a.get("title", "")
						desc = a.get("description", "")
						link = a.get("url", "")
						formatted.append(f"**{title}**\n{desc}\n[Read more]({link})\n")
					answer = f"Latest general news:\n\n" + "\n\n".join(formatted)
					return {"answer": answer}
		if category in fallback_explanations:
			return {"answer": fallback_explanations[category]}
		return {"answer": f"No recent news found for {category}."}
	formatted = []
	for a in articles:
		title = a.get("title", "")
		desc = a.get("description", "")
		link = a.get("url", "")
		formatted.append(f"**{title}**\n{desc}\n[Read more]({link})\n")
	answer = f"Latest news about {category}:\n\n" + "\n\n".join(formatted)
	return {"answer": answer}