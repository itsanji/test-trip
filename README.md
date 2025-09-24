# Trip.com Hotel Data Crawler

This Python script uses Playwright to automate the extraction of hotel room data from Trip.com by:

1. Opening a browser and navigating to the hotel page
2. Executing `window.signature()` to get the phantom token
3. Extracting cookies (UBT_VID) and URL parameters (cityId)
4. Making API requests to get hotel room data for multiple dates
5. Saving responses as JSON files

## Features

- **Automated Browser Control**: Uses Playwright to control a real browser
- **Token Extraction**: Automatically gets phantom tokens via JavaScript execution
- **Cookie Management**: Extracts and uses required cookies for authentication
- **Date Range Crawling**: Iterates through multiple check-in/check-out dates
- **JSON Output**: Saves each day's data to separate JSON files

## Setup

### Quick Setup
```bash
./setup.sh
```

### Manual Setup
```bash
# Install Python dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install
```

## Usage

### Method 1: URL-Based (Recommended)

Simply pass any Trip.com hotel URL to the crawler:

```python
from trip_crawler import crawl_trip_url

# Basic usage - just pass the URL
url = "https://jp.trip.com/hotels/detail/?cityId=4828&hotelId=35953735&checkIn=2025-10-03&checkOut=2025-10-04&crn=1&adult=1&children=0"
success = await crawl_trip_url(url, num_days=7)
```

### Method 2: Run Examples
```bash
python example_usage.py
```

### Method 3: Run Built-in Demo
```bash
python trip_crawler.py
```

### Advanced Usage

```python
from trip_crawler import crawl_trip_url

# With custom output directory and number of days
success = await crawl_trip_url(
    url="https://jp.trip.com/hotels/detail/?cityId=4828&hotelId=35953735&checkIn=2025-10-03&checkOut=2025-10-04&crn=1&adult=1&children=0",
    num_days=10,
    output_dir="./my_hotel_data"
)
```

### URL Requirements

The crawler automatically extracts these parameters from the URL:
- `cityId`: City identifier  
- `hotelId`: Hotel identifier
- `checkIn`: Starting date (YYYY-MM-DD format)
- `checkOut`: End date (used for validation)

### Parameters

- `url`: Trip.com hotel detail URL (required)
- `num_days`: Number of consecutive days to crawl (default: 7)
- `output_dir`: Directory to save JSON files (default: current directory)

## Output

The script creates JSON files named by check-in date:
- `2025-10-03.json` - Hotel data for Oct 3-4, 2025
- `2025-10-04.json` - Hotel data for Oct 4-5, 2025
- etc.

Each JSON file contains the complete API response with room availability, pricing, and hotel details.

## How It Works

1. **Browser Initialization**: Launches Chromium with appropriate headers and settings
2. **For Each Day**:
   - **Page Navigation**: Opens the Trip.com hotel detail page with specific dates
   - **Fresh Token Extraction**: Runs `window.signature()` JavaScript to get a new phantom token
   - **Cookie Extraction**: Extracts UBT_VID and other required cookies
   - **API Request**: Makes POST request to the hotel room list API with fresh token
   - **Data Persistence**: Saves response to a dated JSON file
3. **Token Refresh**: Gets a new phantom token for each day to ensure API requests remain valid

## API Endpoint

The script calls:
```
POST https://jp.trip.com/restapi/soa2/33269/getHotelRoomListOversea
```

With headers including:
- `phantom-token`: Extracted via JavaScript
- `Cookie`: All cookies from the browser session
- Various other headers matching the original curl request

## Error Handling

- Browser automation errors are caught and logged
- API request failures are handled gracefully
- Failed requests are logged but don't stop the crawling process
- Resources are properly cleaned up on exit

## Dependencies

- **playwright**: Browser automation
- **aiohttp**: Async HTTP client for API requests
- **asyncio**: Async/await support (built-in)

## Troubleshooting

### Common Issues

1. **Phantom token not found**: The `window.signature()` function may not be available. Check if the page has fully loaded.

2. **API requests failing**: Ensure the phantom token and cookies are correctly extracted and the headers match the expected format.

3. **Browser launch issues**: Try running with `headless=True` in the browser launch options.

4. **"BaseSubprocessTransport" exceptions**: These are harmless cleanup warnings that appear after successful completion. They don't affect functionality and can be ignored.

### Debug Mode

Set `headless=False` in the `setup_browser()` method to see the browser window and debug page loading issues.

### Clean Output

For cleaner output without asyncio cleanup warnings, use:
```bash
python clean_crawler.py
```

## Notes

- The script includes delays between requests to be respectful to the server
- All dates are handled in YYYY-MM-DD format for input and YYYYMMDD for API requests
- The script maintains the same headers and structure as the original curl command
