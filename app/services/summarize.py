import os
import asyncio
from typing import List, Dict, Any

from typing import Any
import importlib

AsyncOpenAI: Any = None
try:
	_openai = importlib.import_module("openai")
	AsyncOpenAI = getattr(_openai, "AsyncOpenAI", None)
except Exception:
	AsyncOpenAI = None

# Optional Ollama client (sync), used via asyncio.to_thread
_ollama: Any = None
try:
	_ollama = importlib.import_module("ollama")
except Exception:
	_ollama = None


def _norm(text: str) -> str:
	return (text or "").strip().lower()


def _contains_any(text: str, terms: List[str]) -> bool:
	t = _norm(text)
	return any(term in t for term in terms)


async def summarize_answer(query: str, articles: List[Dict[str, Any]]) -> str:
	if not articles:
		return "No relevant articles found."

	# Group articles by source for comparison
	sources = {}
	for article in articles:
		source = article.get('source', 'Unknown')
		if source not in sources:
			sources[source] = []
		sources[source].append(article)

	# Try AI-powered comparison if available
	ollama_model = os.getenv("OLLAMA_MODEL", "").strip()
	if ollama_model and _ollama is not None:
		sources_text = ""
		for source, source_articles in sources.items():
			sources_text += f"\n{source}:\n"
			for a in source_articles[:3]:  # Limit to 3 articles per source
				sources_text += f"- {a.get('title','')}\n"
				if a.get('summary'):
					sources_text += f"  Summary: {a.get('summary','')}\n"
		
		prompt = (
			f"Analyze these news articles about '{query}' from different sources. "
			f"For each major news source, summarize what they are saying about this topic in your own words. "
			f"Then compare and contrast their viewpoints - where do they agree and where do they differ? "
			f"Be specific about the differences in perspective, tone, and focus.\n\n"
			f"Articles by source:\n{sources_text}\n\n"
			f"Format your response as:\n"
			f"1. What [Source Name] says: [Your summary]\n"
			f"2. What [Source Name] says: [Your summary]\n"
			f"3. Comparison: Where they agree: [points]\n"
			f"4. Where they differ: [points]"
		)
		
		try:
			def _call_ollama() -> str:
				resp = _ollama.chat(
					model=ollama_model,
					messages=[
						{"role": "system", "content": "You are a news analyst who compares different media perspectives objectively."},
						{"role": "user", "content": prompt},
					],
				)
				msg = resp.get("message") or {}
				return (msg.get("content") or "").strip()
			text = await asyncio.to_thread(_call_ollama)
			if text:
				return text
		except Exception:
			pass

	# Try OpenAI for comparison
	if os.getenv("OPENAI_API_KEY") and AsyncOpenAI is not None:
		client = AsyncOpenAI()
		sources_text = ""
		for source, source_articles in sources.items():
			sources_text += f"\n{source}:\n"
			for a in source_articles[:3]:  # Limit to 3 articles per source
				sources_text += f"- {a.get('title','')}\n"
				if a.get('summary'):
					sources_text += f"  Summary: {a.get('summary','')}\n"
		
		prompt = (
			f"Analyze these news articles about '{query}' from different sources. "
			f"For each major news source, summarize what they are saying about this topic in your own words. "
			f"Then compare and contrast their viewpoints - where do they agree and where do they differ? "
			f"Be specific about the differences in perspective, tone, and focus.\n\n"
			f"Articles by source:\n{sources_text}\n\n"
			f"Format your response as:\n"
			f"1. What [Source Name] says: [Your summary]\n"
			f"2. What [Source Name] says: [Your summary]\n"
			f"3. Comparison: Where they agree: [points]\n"
			f"4. Where they differ: [points]"
		)
		
		try:
			resp = await client.chat.completions.create(
				model="gpt-4o-mini",
				messages=[
					{"role": "system", "content": "You are a news analyst who compares different media perspectives objectively."},
					{"role": "user", "content": prompt},
				],
				temperature=0.3,
				max_tokens=600,
			)
			return resp.choices[0].message.content or ""
		except Exception:
			pass

	# Fallback: Manual comparison format
	parts: List[str] = []
	parts.append(f"📰 News Analysis: {query.title()}")
	parts.append("=" * 50)
	
	# Show what each source says
	for source, source_articles in sources.items():
		parts.append(f"\n📰 What {source} says:")
		for i, article in enumerate(source_articles[:2], 1):  # Show top 2 per source
			title = article.get('title', '').strip()
			parts.append(f"• {title}")
		parts.append("")
	
	# Simple comparison
	parts.append("🔄 Comparison:")
	parts.append("Different news sources are covering this topic with varying perspectives.")
	parts.append("For detailed analysis, please refer to the individual articles listed above.")
	
	parts.append(f"\n📊 Total sources: {len(sources)}")
	parts.append(f"📊 Total articles: {len(articles)}")

	return "\n".join(parts) 