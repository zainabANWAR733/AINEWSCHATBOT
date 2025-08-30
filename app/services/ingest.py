import os
import asyncio
import time
from typing import List, Dict, Any
import feedparser  # type: ignore
import httpx
from bs4 import BeautifulSoup

DEFAULT_FEEDS = [
	"https://www.thenews.com.pk/rss/1/1",  # The News International - National
	"https://www.thenews.com.pk/rss/1/4",  # The News International - Business
	"https://www.dawn.com/latest-news",    # Dawn Latest (HTML)
	"https://feeds.bbci.co.uk/news/world/rss.xml",  # BBC World News
	"https://feeds.reuters.com/reuters/worldNews",  # Reuters World News
	"https://rss.cnn.com/rss/edition.rss",  # CNN International
	"https://feeds.npr.org/1001/rss.xml",  # NPR News
	"https://www.aljazeera.com/xml/rss/all.xml",  # Al Jazeera
	"https://feeds.washingtonpost.com/rss/world",  # Washington Post World
	"https://feeds.feedburner.com/ndtvnews-world-news",  # NDTV World News
	"https://feeds.bbci.co.uk/news/middle_east/rss.xml",  # BBC Middle East
	"https://feeds.reuters.com/reuters/MideastCrisis",  # Reuters Middle East Crisis
	"https://rss.cnn.com/rss/edition_world.rss",  # CNN World
	"https://feeds.skynews.com/feeds/rss/world.xml",  # Sky News World
	"https://www.guardian.com/world/rss",  # Guardian World
	"https://feeds.foxnews.com/foxnews/world",  # Fox News World
	"https://www.geo.tv/rss/1/1",  # Geo News - National
	"https://www.geo.tv/rss/1/4",  # Geo News - Business
	"https://city42.tv/rss/1/1",  # City42 - Lahore News
]


class NewsIngestor:
	def __init__(self) -> None:
		self._cache: List[Dict[str, Any]] = []
		self._last_refresh: float = 0.0
		self._ttl_seconds: int = int(os.getenv("NEWS_TTL_SECONDS", "60"))  # Reduced to 1 minute for faster updates
		self.feeds = {
			"dawn": "https://www.dawn.com/rss",
			"jang": "https://jang.com.pk/rss",
			"bbc": "http://feeds.bbci.co.uk/news/world/rss.xml"
		}

	async def get_articles(self) -> List[Dict[str, Any]]:
		now = time.time()
		if not self._cache or (now - self._last_refresh) > self._ttl_seconds:
			await self._refresh()
		return self._cache
	
	async def force_refresh(self) -> List[Dict[str, Any]]:
		"""Force refresh the cache regardless of TTL"""
		await self._refresh()
		return self._cache

	async def _refresh(self) -> None:
		feeds_env = os.getenv("NEWS_FEEDS")
		feeds = [f.strip() for f in feeds_env.split(",")] if feeds_env else DEFAULT_FEEDS
		articles: List[Dict[str, Any]] = []
		for url in feeds:
			if "dawn.com/latest-news" in url:
				try:
					latest = await self._fetch_dawn_latest(url)
					articles.extend(latest)
					continue
				except Exception:
					pass
			try:
				parsed = await asyncio.to_thread(feedparser.parse, url)
				for entry in parsed.entries:
					articles.append({
						"title": entry.get("title", ""),
						"summary": entry.get("summary", ""),
						"link": entry.get("link", ""),
						"published": entry.get("published", ""),
						"source": parsed.feed.get("title", "") or url,
					})
			except Exception:
				continue
		self._cache = articles
		self._last_refresh = time.time()

	async def _fetch_dawn_latest(self, url: str) -> List[Dict[str, Any]]:
		items: List[Dict[str, Any]] = []
		async with httpx.AsyncClient(timeout=15) as client:
			resp = await client.get(url)
			html = resp.text
			soup = BeautifulSoup(html, "html.parser")
			for a in soup.select("a.story__link, h2.story__title a"):
				title = (a.get_text() or "").strip()
				link_val = a.get("href") or ""
				if isinstance(link_val, list):
					link_val = link_val[0] if link_val else ""
				link = str(link_val)
				if not title or not link:
					continue
				if link and not link.startswith("http"):
					link = f"https://www.dawn.com{link}"
				items.append({
					"title": title,
					"summary": "",
					"link": link,
					"published": "",
					"source": "DAWN - Latest",
				})
		return items

	async def _fetch_live_news(self) -> List[Dict[str, Any]]:
		articles = []
		for source, url in self.feeds.items():
			try:
				parsed = await asyncio.to_thread(feedparser.parse, url)
				for entry in parsed.entries:
					articles.append({
						"title": entry.get("title", ""),
						"summary": entry.get("summary", ""),
						"link": entry.get("link", ""),
						"source": source.title(),
						"date": entry.get("published", ""),
					})
			except Exception:
				continue
		return articles