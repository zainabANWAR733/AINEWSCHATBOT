import asyncio
from app.services.ingest import NewsIngestor
from app.services.rank import rank_articles

async def debug_query():
    print("Debugging Query System...")
    print("=" * 50)
    
    # Get articles
    ingestor = NewsIngestor()
    articles = await ingestor.get_articles()
    print(f"Total articles: {len(articles)}")
    
    # Test queries
    test_queries = [
        "Pakistan",
        "flood",
        "PTI",
        "OIC",
        "economy",
        "latest news",
        "breaking news"
    ]
    
    for query in test_queries:
        print(f"\n--- Testing query: '{query}' ---")
        ranked = rank_articles(query, articles, top_k=3)
        print(f"Found {len(ranked)} relevant articles")
        
        if ranked:
            for i, article in enumerate(ranked, 1):
                print(f"{i}. {article['title']}")
                print(f"   Source: {article.get('source', 'Unknown')}")
        else:
            print("No articles found!")
            
        # Show some sample titles for debugging
        print(f"\nSample titles from all articles:")
        for i, article in enumerate(articles[:3], 1):
            print(f"{i}. {article['title']}")

if __name__ == "__main__":
    asyncio.run(debug_query())
