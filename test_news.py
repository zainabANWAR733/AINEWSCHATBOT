import asyncio
import os
from app.services.ingest import NewsIngestor

async def test_news():
    print("Testing News Ingestion Service...")
    print("=" * 50)
    
    # Check environment variables
    feeds_env = os.getenv("NEWS_FEEDS")
    print(f"NEWS_FEEDS env var: {feeds_env}")
    
    # Test the ingestor
    ingestor = NewsIngestor()
    try:
        articles = await ingestor.get_articles()
        print(f"\nFound {len(articles)} articles")
        print("-" * 30)
        
        if articles:
            for i, article in enumerate(articles[:5], 1):
                print(f"{i}. {article['title']}")
                print(f"   Source: {article.get('source', 'Unknown')}")
                print(f"   Link: {article.get('link', 'No link')}")
                print()
        else:
            print("No articles found!")
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_news())
