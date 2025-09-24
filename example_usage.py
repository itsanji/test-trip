#!/usr/bin/env python3
"""
Simple usage example for the Trip.com crawler
Shows how to use the flexible URL-based interface
"""

import asyncio
from trip_crawler import crawl_trip_url


async def example_basic_usage():
    """Basic example: Just pass a URL and get JSON files"""
    print("=== Basic Usage Example ===")
    
    # Your Trip.com hotel URL
    url = "https://jp.trip.com/hotels/detail/?cityId=4828&hotelId=35953735&checkIn=2025-10-03&checkOut=2025-10-04&crn=1&adult=1&children=0"
    
    # Crawl 5 days starting from the check-in date in the URL
    success = await crawl_trip_url(url, num_days=5)
    
    if success:
        print("✓ Crawling completed! Check the JSON files in the current directory.")
    else:
        print("✗ Crawling failed. Check the error messages above.")


async def example_with_custom_output():
    """Example with custom output directory"""
    print("\n=== Custom Output Directory Example ===")
    
    url = "https://jp.trip.com/hotels/detail/?cityId=4828&hotelId=35953735&checkIn=2025-10-10&checkOut=2025-10-11&crn=1&adult=1&children=0"
    
    # Save files to a specific directory
    success = await crawl_trip_url(
        url=url, 
        num_days=3, 
        output_dir="./hotel_data_oct"
    )
    
    if success:
        print("✓ Files saved to ./hotel_data_oct/ directory")
    else:
        print("✗ Crawling failed")


async def example_multiple_hotels():
    """Example: Crawl multiple different hotels"""
    print("\n=== Multiple Hotels Example ===")
    
    hotels = [
        {
            "name": "Hyatt Regency Tokyo Bay",
            "url": "https://jp.trip.com/hotels/detail/?cityId=4828&hotelId=35953735&checkIn=2025-10-03&checkOut=2025-10-04&crn=1&adult=1&children=0",
            "output_dir": "./hyatt_data"
        },
        # Add more hotels here as needed
        # {
        #     "name": "Another Hotel",
        #     "url": "https://jp.trip.com/hotels/detail/?cityId=XXXX&hotelId=XXXXXX&checkIn=2025-10-03&checkOut=2025-10-04&crn=1&adult=1&children=0",
        #     "output_dir": "./another_hotel_data"
        # }
    ]
    
    for hotel in hotels:
        print(f"\nCrawling {hotel['name']}...")
        success = await crawl_trip_url(
            url=hotel['url'],
            num_days=3,
            output_dir=hotel['output_dir']
        )
        
        if success:
            print(f"✓ {hotel['name']} data saved to {hotel['output_dir']}")
        else:
            print(f"✗ Failed to crawl {hotel['name']}")


if __name__ == "__main__":
    # Run the examples
    asyncio.run(example_basic_usage())
    asyncio.run(example_with_custom_output())
    asyncio.run(example_multiple_hotels())
