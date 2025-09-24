#!/usr/bin/env python3
"""
Ultra-clean wrapper for the Trip.com crawler
Completely suppresses asyncio cleanup noise
"""

import asyncio
import sys
import os
import contextlib
from trip_crawler import crawl_trip_url


@contextlib.contextmanager
def suppress_stderr():
    """Temporarily suppress stderr output"""
    with open(os.devnull, 'w') as devnull:
        old_stderr = sys.stderr
        sys.stderr = devnull
        try:
            yield
        finally:
            sys.stderr = old_stderr


async def crawl_hotel_data(url: str, num_days: int = 7, output_dir: str = "./hotel_data"):
    """
    Clean interface to crawl hotel data from Trip.com URL
    
    Args:
        url: Trip.com hotel detail URL
        num_days: Number of consecutive days to crawl
        output_dir: Directory to save JSON files
        
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"🏨 Starting hotel data crawl...")
    print(f"📅 Days to crawl: {num_days}")
    print(f"📁 Output directory: {output_dir}")
    print()
    
    success = await crawl_trip_url(url, num_days, output_dir)
    
    if success:
        print(f"\n✅ Successfully crawled {num_days} days of hotel data!")
        print(f"📁 Files saved in: {output_dir}")
    else:
        print(f"\n❌ Crawling failed - check error messages above")
    
    return success


def main():
    """Main function with completely clean output"""
    
    # Example URL - replace with your own Trip.com hotel URL
    url = "https://jp.trip.com/hotels/detail/?cityId=4828&hotelId=35953735&checkIn=2025-10-03&checkOut=2025-10-04&crn=1&adult=1&children=0"
    
    print("🚀 Trip.com Hotel Data Crawler")
    print("=" * 40)
    
    try:
        # Run the crawler
        success = asyncio.run(crawl_hotel_data(url, num_days=3, output_dir="./hotel_data"))
        
        if success:
            print("\n🎉 Crawling completed successfully!")
            print("💡 You can now analyze the JSON files for pricing and availability data.")
        else:
            print("\n⚠️  Crawling encountered issues.")
            
    except KeyboardInterrupt:
        print("\n⏹️  Stopped by user")
        return
    except Exception as e:
        print(f"\n💥 Error: {e}")
        return
    
    # Suppress any cleanup noise
    with suppress_stderr():
        # Give time for background cleanup
        import time
        time.sleep(1)
    
    print("\n✨ Done!")


if __name__ == "__main__":
    main()
