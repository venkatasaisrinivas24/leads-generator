# main.py

import configparser
import pandas as pd
from scraper.gmaps_scraper import GoogleMapsScraper

def save_results(data, config):
    """Saves all data to one file, and filtered leads to another."""
    if not data:
        print("No data was scraped. Exiting.")
        return

    # Create a pandas DataFrame
    df = pd.DataFrame(data)
    
    # --- Save ALL scraped data ---
    all_data_filename = f"all_data_{config['ScraperSettings']['search_query'].replace(' ', '_')}.xlsx"
    df.to_excel(all_data_filename, index=False)
    print(f"\nSaved all {len(df)} scraped businesses to '{all_data_filename}'")
    
    # --- Filter for your target leads (no website) ---
    leads_df = df[df['website'] == 'No Website Found'].copy()
    
    if leads_df.empty:
        print("Scraping complete, but no businesses were found without a website.")
    else:
        output_filename = config['OutputSettings']['output_filename']
        leads_df.to_excel(output_filename, index=False)
        print(f"\nSUCCESS! Found {len(leads_df)} leads without a website.")
        print(f"Your target leads file is saved as '{output_filename}'")

def main():
    """Main function to run the bot."""
    config = configparser.ConfigParser()
    config.read('config.ini')

    search_query = config['ScraperSettings']['search_query']
    total_results = int(config['ScraperSettings']['total_results_to_scrape'])
    is_headless = config['ScraperSettings'].getboolean('headless_mode')

    # Initialize and run the scraper
    scraper = GoogleMapsScraper(search_query, total_results, is_headless)
    scraped_data = scraper.run()
    
    # Save the results
    save_results(scraped_data, config)

if __name__ == "__main__":
    main()