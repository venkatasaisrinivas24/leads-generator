# scraper/gmaps_scraper.py

import time
import re
import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright, expect

class GoogleMapsScraper:
    def __init__(self, search_query, total, is_headless=True):
        self.search_query = search_query
        self.total = total
        self.is_headless = is_headless

    def _scrape_website_details(self, website_url):
        """Visits a website to find an email and social media links."""
        details = {'email': None, 'socials': {}}
        try:
            if not website_url.startswith(('http://', 'https://')):
                website_url = 'http://' + website_url

            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
            response = requests.get(website_url, headers=headers, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')

            email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
            emails = re.findall(email_pattern, soup.get_text())
            if emails:
                details['email'] = emails[0]

            social_patterns = {
                'linkedin': r'linkedin\.com/company/[^"\']+', 'facebook': r'facebook\.com/[^"\']+',
                'twitter': r'twitter\.com/[^"\']+', 'instagram': r'instagram\.com/[^"\']+'
            }
            for platform, pattern in social_patterns.items():
                match = re.search(pattern, str(soup))
                if match:
                    details['socials'][platform] = "https://" + match.group(0)

        except requests.RequestException as e:
            print(f"Could not fetch website {website_url}: {e}")
        return details

    def _extract_data(self, page):
        """Extracts and returns detailed data for a single business listing."""
        name_locator = page.locator('//h1[contains(@class, "DUwDvf")]')
        address_locator = page.locator('//button[@data-item-id="address"]')
        website_locator = page.locator('//a[@data-tooltip="Open website"]')
        phone_locator = page.locator('//button[contains(@data-item-id, "phone:tel:")]')
        category_locator = page.locator('//button[contains(@jsaction, "category")]')
        rating_reviews_locator = page.locator('//div[contains(@class, "F7nice")]')

        try: name = name_locator.first.inner_text()
        except Exception: name = "N/A"
            
        address = address_locator.first.inner_text() if address_locator.count() > 0 else None
        website = website_locator.first.get_attribute('href') if website_locator.count() > 0 else None
        phone = phone_locator.first.inner_text() if phone_locator.count() > 0 else None
        category = category_locator.first.inner_text() if category_locator.count() > 0 else None
        total_score, reviews_count = None, None
        if rating_reviews_locator.count() > 0:
            rating_text = rating_reviews_locator.first.inner_text()
            parts = re.findall(r'[\d\.]+', rating_text.replace(',', ''))
            if parts:
                total_score = float(parts[0]) if parts[0] != '.' else None
                if len(parts) > 1: reviews_count = int(parts[1])
        url = page.url
        return { "place_name": name, "total_score": total_score, "reviews_count": reviews_count, "category": category, "address": address, "website": website, "phone": phone, "url": url }

    def run(self, deep_scrape=False):
        """Main method to run the scraping process and yield results."""
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.is_headless)
            page = browser.new_page()

            print(f"Starting bot for: '{self.search_query}'")
            page.goto("https://www.google.com/maps", timeout=60000)
            page.wait_for_selector("#searchboxinput")
            page.locator("#searchboxinput").fill(self.search_query)
            page.keyboard.press("Enter")
            
            results_panel_selector = 'div[role="feed"]'
            page.wait_for_selector(results_panel_selector, state='visible', timeout=30000)
            scrollable_div = page.locator(results_panel_selector)
            
            print("Scrolling to load all results...")
            previous_count = -1
            while True:
                scrollable_div.evaluate("node => node.scrollTop = node.scrollHeight")
                time.sleep(3)
                current_results_count = scrollable_div.locator('a[href*="/maps/place/"]').count()
                print(f"Loaded {current_results_count} results so far...")
                if current_results_count >= self.total or current_results_count == previous_count:
                    break
                previous_count = current_results_count
            
            listings = scrollable_div.locator('a[href*="/maps/place/"]').all()
            
            scraped_count = 0
            for listing in listings:
                if scraped_count >= self.total: break
                listing.click()
                business_title_locator = page.locator('//h1[contains(@class, "DUwDvf")]')
                
                try:
                    expect(business_title_locator.first).to_be_visible(timeout=10000)
                    time.sleep(1)
                    scraped_data = self._extract_data(page)
                    
                    if deep_scrape and scraped_data.get("website"):
                        print(f"Deep scraping website: {scraped_data['website']}")
                        website_details = self._scrape_website_details(scraped_data['website'])
                        scraped_data.update(website_details)
                    
                    yield scraped_data
                    scraped_count += 1
                except Exception as e:
                    print(f"Could not load details for a listing, skipping. Error: {e}")
            
            browser.close()
            print("Data extraction complete.")