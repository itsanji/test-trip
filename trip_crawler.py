#!/usr/bin/env python3
"""
Trip.com Hotel Data Crawler using Playwright
Extracts hotel room data by automating browser interactions and API calls
"""

import asyncio
import json
import re
import signal
import sys
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Tuple
from urllib.parse import urlparse, parse_qs
import aiohttp
from playwright.async_api import async_playwright, Browser, Page


class TripCrawler:
    def __init__(self):
        self.base_url = "https://jp.trip.com/hotels/detail/"
        self.api_url = "https://jp.trip.com/restapi/soa2/33269/getHotelRoomListOversea"
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.playwright = None
    
    def parse_trip_url(self, url: str) -> Tuple[str, str, str, str]:
        """
        Parse a Trip.com URL to extract cityId, hotelId, checkIn, and checkOut
        
        Args:
            url: Trip.com hotel detail URL
            
        Returns:
            Tuple of (city_id, hotel_id, check_in, check_out)
            
        Raises:
            ValueError: If URL is invalid or missing required parameters
        """
        try:
            parsed_url = urlparse(url)
            
            # Validate domain
            if 'trip.com' not in parsed_url.netloc:
                raise ValueError(f"Invalid domain: {parsed_url.netloc}. Expected trip.com domain.")
            
            # Validate path
            if '/hotels/detail/' not in parsed_url.path:
                raise ValueError(f"Invalid path: {parsed_url.path}. Expected /hotels/detail/ path.")
            
            query_params = parse_qs(parsed_url.query)
            
            # Extract required parameters
            city_id = query_params.get('cityId', [None])[0]
            hotel_id = query_params.get('hotelId', [None])[0]
            check_in = query_params.get('checkIn', [None])[0]
            check_out = query_params.get('checkOut', [None])[0]
            
            # Validate required parameters
            if not city_id:
                raise ValueError("Missing required parameter: cityId")
            if not hotel_id:
                raise ValueError("Missing required parameter: hotelId")
            if not check_in:
                raise ValueError("Missing required parameter: checkIn")
            if not check_out:
                raise ValueError("Missing required parameter: checkOut")
            
            # Validate date format (should be YYYY-MM-DD)
            try:
                datetime.strptime(check_in, '%Y-%m-%d')
                datetime.strptime(check_out, '%Y-%m-%d')
            except ValueError as e:
                raise ValueError(f"Invalid date format. Expected YYYY-MM-DD: {e}")
            
            print(f"✓ Parsed URL successfully:")
            print(f"  City ID: {city_id}")
            print(f"  Hotel ID: {hotel_id}")
            print(f"  Check-in: {check_in}")
            print(f"  Check-out: {check_out}")
            
            return city_id, hotel_id, check_in, check_out
            
        except Exception as e:
            raise ValueError(f"Failed to parse URL '{url}': {e}")
        
    async def setup_browser(self):
        """Initialize Playwright browser with proper settings"""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=True,  # Using headless mode for better performance
            args=[
                '--no-sandbox',
                '--disable-blink-features=AutomationControlled',
                '--disable-web-security',
                '--disable-features=VizDisplayCompositor',
                '--disable-dev-shm-usage',
                '--disable-gpu',
                '--no-first-run',
                '--disable-background-timer-throttling',
                '--disable-backgrounding-occluded-windows',
                '--disable-renderer-backgrounding'
            ]
        )
        
        context = await self.browser.new_context(
            user_agent="Mozilla/5.0 (X11; Linux x86_64; rv:143.0) Gecko/20100101 Firefox/143.0",
            viewport={'width': 1920, 'height': 1080},
            extra_http_headers={
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate, br, zstd'
            }
        )
        
        self.page = await context.new_page()
        
    async def get_phantom_token_and_cookies(self, city_id: str, hotel_id: str, check_in: str, check_out: str) -> Dict[str, Any]:
        """Navigate to hotel page and extract fresh phantom token and cookies for the specific dates"""
        url = f"{self.base_url}?cityId={city_id}&hotelId={hotel_id}&checkIn={check_in}&checkOut={check_out}&crn=1&adult=1&children=0"
        
        print(f"Navigating to: {url}")
        
        try:
            # Try with domcontentloaded first, then fallback to load
            await self.page.goto(url, wait_until='domcontentloaded', timeout=60000)
            print("Page loaded successfully with domcontentloaded")
            
            # Wait for the page to stabilize
            await self.page.wait_for_timeout(5000)
            
            # Try to wait for specific elements that indicate the page is ready
            try:
                await self.page.wait_for_selector('body', timeout=10000)
                print("Body element found")
            except Exception as e:
                print(f"Warning: Could not find body element: {e}")
                
        except Exception as e:
            print(f"Failed with domcontentloaded, trying with load: {e}")
            try:
                await self.page.goto(url, wait_until='load', timeout=60000)
                print("Page loaded successfully with load")
                await self.page.wait_for_timeout(5000)
            except Exception as e2:
                print(f"Failed with load as well: {e2}")
                # Try one more time with no wait condition
                try:
                    await self.page.goto(url, timeout=60000)
                    print("Page loaded without wait condition")
                    await self.page.wait_for_timeout(8000)
                except Exception as e3:
                    print(f"All navigation attempts failed: {e3}")
                    raise e3
        
        # Extract city ID from URL
        parsed_url = urlparse(url)
        query_params = parse_qs(parsed_url.query)
        extracted_city_id = query_params.get('cityId', [None])[0]
        
        # Get phantom token by executing window.signature()
        phantom_token = None
        for attempt in range(3):
            try:
                print(f"Attempting to get phantom token (attempt {attempt + 1}/3)...")
                
                # Wait for the window.signature function to be available
                await self.page.wait_for_function('typeof window.signature === "function"', timeout=30000)
                print("window.signature function is available")
                
                phantom_token = await self.page.evaluate('window.signature()')
                if phantom_token:
                    print(f"Phantom token extracted: {phantom_token[:50]}...")
                    break
                else:
                    print("Phantom token is empty, retrying...")
                    await self.page.wait_for_timeout(3000)
                    
            except Exception as e:
                print(f"Error getting phantom token (attempt {attempt + 1}): {e}")
                if attempt < 2:  # Not the last attempt
                    await self.page.wait_for_timeout(5000)
                    # Try to reload the page
                    try:
                        await self.page.reload(wait_until='domcontentloaded', timeout=30000)
                        await self.page.wait_for_timeout(3000)
                    except Exception as reload_error:
                        print(f"Failed to reload page: {reload_error}")
        
        if not phantom_token:
            print("Failed to get phantom token after all attempts")
            return None
            
        # Extract UBT_VID from cookies
        cookies = await self.page.context.cookies()
        ubt_vid = None
        all_cookies_str = ""
        
        for cookie in cookies:
            if cookie['name'] == 'UBT_VID':
                ubt_vid = cookie['value']
            all_cookies_str += f"{cookie['name']}={cookie['value']}; "
        
        all_cookies_str = all_cookies_str.rstrip('; ')
        
        print(f"UBT_VID extracted: {ubt_vid}")
        print(f"City ID extracted: {extracted_city_id}")
        
        return {
            'phantom_token': phantom_token,
            'ubt_vid': ubt_vid,
            'city_id': extracted_city_id,
            'cookies': all_cookies_str,
            'url': url
        }
    
    async def make_api_request(self, data: Dict[str, Any], check_in_date: str, check_out_date: str, hotel_id: str) -> Dict[str, Any]:
        """Make API request to get hotel room data"""
        
        # Format dates for API (YYYYMMDD format)
        check_in_api = check_in_date.replace('-', '')
        check_out_api = check_out_date.replace('-', '')
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64; rv:143.0) Gecko/20100101 Firefox/143.0',
            'Accept': 'application/json',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br, zstd',
            'Referer': data['url'],
            'content-type': 'application/json',
            'cookieOrigin': 'https://jp.trip.com',
            'phantom-token': data['phantom_token'],
            'Origin': 'https://jp.trip.com',
            'Cookie': data['cookies'],
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-origin',
        }
        
        payload = {
            "search": {
                "isRSC": False,
                "isSSR": False,
                "hotelId": int(hotel_id),
                "roomId": 0,
                "checkIn": check_in_api,
                "checkOut": check_out_api,
                "roomQuantity": 1,
                "adult": 1,
                "childInfoItems": [],
                "isIjtb": False,
                "priceType": 2,
                "hotelUniqueKey": "",
                "mustShowRoomList": [],
                "location": {
                    "geo": {
                        "cityID": int(data['city_id'])
                    }
                },
                "filters": [],
                "meta": {
                    "fgt": -1,
                    "roomkey": "",
                    "minCurr": "",
                    "minPrice": "",
                    "roomToken": ""
                },
                "hasAidInUrl": False,
                "cancelPolicyType": 0,
                "fixSubhotel": 0,
                "listTraceId": "",
                "abResultEntities": [
                    {"key": "221221_IBU_ormlp", "value": "A"},
                    {"key": "230815_IBU_pcpto", "value": "B"},
                    {"key": "240530_IBU_Opdp", "value": "B"},
                    {"key": "241121_IBU_oldr", "value": "B"}
                ],
                "extras": {
                    "loginAB": "",
                    "exposeBedInfos": "",
                    "enableChildAgeGroup": "T",
                    "needEntireSetRoomDesc": ""
                }
            },
            "head": {
                "platform": "PC",
                "cver": "0",
                "cid": data['ubt_vid'],
                "bu": "IBU",
                "group": "trip",
                "aid": "",
                "sid": "",
                "ouid": "",
                "locale": "ja-JP",
                "timezone": "9",
                "currency": "JPY",
                "pageId": "10320668147",
                "vid": data['ubt_vid'],
                "guid": "",
                "isSSR": False,
                "extension": [
                    {"name": "cityId", "value": ""},
                    {"name": "checkIn", "value": check_in_date},
                    {"name": "checkOut", "value": check_out_date}
                ]
            }
        }
        
        print(f"Making API request for dates: {check_in_date} to {check_out_date}")
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                self.api_url,
                headers=headers,
                json=payload,
                compress=True
            ) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    print(f"API request failed with status: {response.status}")
                    text = await response.text()
                    print(f"Error response: {text}")
                    return None
    
    async def save_response(self, response_data: Dict[str, Any], check_in_date: str, output_dir: str = "."):
        """Save API response to JSON file"""
        import os
        filename = os.path.join(output_dir, f"{check_in_date}.json")
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(response_data, f, ensure_ascii=False, indent=2)
        print(f"Saved response to {filename}")
    
    async def crawl_date_range(self, city_id: str, hotel_id: str, start_date: str, num_days: int = 7, output_dir: str = ".") -> bool:
        """Crawl hotel data for a range of dates"""
        import os
        success_count = 0
        
        # Create output directory if it doesn't exist
        if output_dir != "." and not os.path.exists(output_dir):
            os.makedirs(output_dir)
            print(f"Created output directory: {output_dir}")
        
        try:
            await self.setup_browser()
            print("Browser setup completed")
            
            # Parse start date
            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            
            print("Starting date iteration with fresh phantom token for each day...")
            
            # Iterate through dates, getting fresh phantom token for each day
            for i in range(num_days):
                current_check_in = start_dt + timedelta(days=i)
                current_check_out = current_check_in + timedelta(days=1)
                
                check_in_str = current_check_in.strftime('%Y-%m-%d')
                check_out_str = current_check_out.strftime('%Y-%m-%d')
                
                print(f"\n--- Processing day {i+1}/{num_days}: {check_in_str} ---")
                
                # Get fresh phantom token and cookies for this day
                print(f"Getting fresh phantom token for {check_in_str}...")
                day_data = await self.get_phantom_token_and_cookies(
                    city_id, hotel_id, check_in_str, check_out_str
                )
                
                if not day_data or not day_data.get('phantom_token'):
                    print(f"✗ Failed to get phantom token for {check_in_str}, skipping...")
                    continue
                
                # Make API request with fresh token
                try:
                    response = await self.make_api_request(
                        day_data, check_in_str, check_out_str, hotel_id
                    )
                    
                    if response:
                        await self.save_response(response, check_in_str, output_dir)
                        success_count += 1
                        print(f"✓ Successfully saved data for {check_in_str}")
                    else:
                        print(f"✗ Failed to get data for {check_in_str}")
                        
                except Exception as api_error:
                    print(f"✗ API request failed for {check_in_str}: {api_error}")
                
                # Small delay between requests
                if i < num_days - 1:  # Don't wait after the last request
                    print("Waiting 3 seconds before next request...")
                    await asyncio.sleep(3)
            
            print(f"\n=== Crawling Summary ===")
            print(f"Total days processed: {num_days}")
            print(f"Successful requests: {success_count}")
            print(f"Failed requests: {num_days - success_count}")
            
            if success_count > 0:
                print("✓ Crawling completed with some success!")
                return True
            else:
                print("✗ No data was successfully retrieved")
                return False
                
        except Exception as e:
            print(f"Critical error during crawling: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            await self._cleanup_browser()

    async def crawl_from_url(self, url: str, num_days: int = 7, output_dir: str = ".") -> bool:
        """
        Crawl hotel data starting from a Trip.com URL
        
        Args:
            url: Trip.com hotel detail URL
            num_days: Number of consecutive days to crawl (default: 7)
            output_dir: Directory to save JSON files (default: current directory)
            
        Returns:
            bool: True if crawling was successful, False otherwise
        """
        try:
            # Parse the URL to extract parameters
            city_id, hotel_id, check_in, check_out = self.parse_trip_url(url)
            
            # Use the check_in date from the URL as the starting date
            success = await self.crawl_date_range(
                city_id=city_id,
                hotel_id=hotel_id, 
                start_date=check_in,
                num_days=num_days,
                output_dir=output_dir
            )
            
            return success
            
        except ValueError as e:
            print(f"✗ URL parsing error: {e}")
            return False
        except Exception as e:
            print(f"✗ Crawling error: {e}")
            return False

    async def _cleanup_browser(self):
        """Internal method to properly clean up browser resources"""
        if self.browser:
            try:
                print("Closing browser...")
                # Close all contexts first
                for context in self.browser.contexts:
                    await context.close()
                # Then close the browser
                await self.browser.close()
                self.browser = None
                self.page = None
                print("Browser closed")
            except Exception as e:
                print(f"Warning: Error during browser cleanup: {e}")
        
        # Clean up playwright instance
        if self.playwright:
            try:
                await self.playwright.stop()
                self.playwright = None
            except Exception as e:
                print(f"Warning: Error during playwright cleanup: {e}")

    async def cleanup(self):
        """Clean up resources"""
        await self._cleanup_browser()


async def crawl_trip_url(url: str, num_days: int = 7, output_dir: str = ".") -> bool:
    """
    Convenient function to crawl hotel data from a Trip.com URL
    
    Args:
        url: Trip.com hotel detail URL
        num_days: Number of consecutive days to crawl (default: 7)
        output_dir: Directory to save JSON files (default: current directory)
        
    Returns:
        bool: True if crawling was successful, False otherwise
    """
    crawler = TripCrawler()
    try:
        success = await crawler.crawl_from_url(url, num_days, output_dir)
        return success
    except KeyboardInterrupt:
        print("\nCrawling interrupted by user")
        return False
    except Exception as e:
        print(f"Crawling failed: {e}")
        return False
    finally:
        await crawler.cleanup()


async def shutdown_handler():
    """Graceful shutdown handler"""
    print("\nShutting down gracefully...")
    # Cancel all running tasks except the current one
    tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
    if tasks:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def main():
    """Main function to run the crawler - demonstrates both URL-based and parameter-based usage"""
    
    print("=== Trip.com Hotel Data Crawler ===\n")
    
    try:
        # Example 1: URL-based crawling (recommended)
        print("Example 1: Crawling from URL")
        url = "https://jp.trip.com/hotels/detail/?cityId=4828&hotelId=35953735&checkIn=2025-10-03&checkOut=2025-10-04&crn=1&adult=1&children=0"
        success = await crawl_trip_url(url, num_days=20, output_dir="./url_results")
        
        if success:
            print("✓ URL-based crawling completed successfully!\n")
        else:
            print("✗ URL-based crawling failed!\n")
        
        # Example 2: Direct parameter usage (legacy method)
        # print("Example 2: Crawling with direct parameters")
        # crawler = TripCrawler()
        # try:
        #     success = await crawler.crawl_date_range(
        #         city_id="4828",
        #         hotel_id="35953735", 
        #         start_date="2025-10-06",
        #         num_days=20,
        #         output_dir="./param_results"
        #     )
            
        #     if success:
        #         print("✓ Parameter-based crawling completed successfully!")
        #     else:
        #         print("✗ Parameter-based crawling failed!")
                
        # except Exception as e:
        #     print(f"Parameter-based crawling failed: {e}")
        # finally:
        #     await crawler.cleanup()
            
        print("\n✓ All examples completed!")
        
    except KeyboardInterrupt:
        print("\nCrawling interrupted by user")
        await shutdown_handler()
    except Exception as e:
        print(f"Main function failed: {e}")
        await shutdown_handler()
    
    # Proper cleanup sequence
    await shutdown_handler()
    print("✨ Clean shutdown completed!")


def run_with_clean_shutdown():
    """Run the main function with proper cleanup to prevent asyncio errors"""
    try:
        # Set up signal handlers for clean shutdown
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # Run the main coroutine
        loop.run_until_complete(main())
        
        # Properly close the loop
        pending = asyncio.all_tasks(loop)
        if pending:
            loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
        
        loop.close()
        
    except KeyboardInterrupt:
        print("\nShutdown requested...")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        # Ensure everything is cleaned up
        try:
            if not loop.is_closed():
                loop.close()
        except:
            pass


if __name__ == "__main__":
    run_with_clean_shutdown()
