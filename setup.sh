#!/bin/bash

# Setup script for Trip.com crawler

echo "Setting up Trip.com crawler environment..."

# Install Python dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt

# Install Playwright browsers
echo "Installing Playwright browsers..."
playwright install

# Make the crawler executable
chmod +x trip_crawler.py

echo "Setup complete!"
echo ""
echo "To run the crawler:"
echo "python trip_crawler.py"
echo ""
echo "Or make it executable and run directly:"
echo "./trip_crawler.py"
