#!/usr/bin/env python3
"""
Clean wrapper for running the Trip.com crawler
Suppresses harmless asyncio cleanup warnings
"""

import asyncio
import warnings
import sys
from trip_crawler import crawl_trip_url, TripCrawler


def suppress_asyncio_warnings():
    """Suppress harmless asyncio cleanup warnings"""
    warnings.filterwarnings("ignore", category=RuntimeWarning, message=".*Event loop is closed.*")
    warnings.filterwarnings("ignore", category=RuntimeWarning, message=".*coroutine.*was never awaited.*")


async def simple_crawl_example():
    """Simple example of using the crawler"""
    print("=== Trip.com Crawler - Simple Example ===\n")
    
    # Example URL - replace with your own
    url = "https://jp.trip.com/hotels/detail/?cityId=4828&hotelId=35953735&checkIn=2025-10-03&checkOut=2025-10-04&crn=1&adult=1&children=0"
    
    print("Starting crawl...")
    success = await crawl_trip_url(
        url=url,
        num_days=3,
        output_dir="./crawler_output"
    )
    
    if success:
        print("\n✅ Crawling completed successfully!")
        print("📁 Check the './crawler_output' directory for JSON files")
    else:
        print("\n❌ Crawling failed - check the error messages above")
    
    return success


async def custom_crawl_example():
    """Example with custom parameters"""
    print("\n=== Custom Parameters Example ===\n")
    
    crawler = TripCrawler()
    try:
        success = await crawler.crawl_date_range(
            city_id="4828",
            hotel_id="35953735",
            start_date="2025-10-10", 
            num_days=5,
            output_dir="./custom_output"
        )
        
        if success:
            print("\n✅ Custom crawling completed successfully!")
        else:
            print("\n❌ Custom crawling failed")
            
        return success
        
    finally:
        await crawler.cleanup()


def main():
    """Main function with clean error handling"""
    suppress_asyncio_warnings()
    
    try:
        # Run the simple example
        success = asyncio.run(simple_crawl_example())
        
        if success:
            print("\n🎉 All done! Your hotel data has been saved.")
        else:
            print("\n⚠️  Some issues occurred during crawling.")
            
    except KeyboardInterrupt:
        print("\n⏹️  Crawling stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
