# app.py

from flask import Flask, render_template, request, Response, stream_with_context
import json
from scraper.gmaps_scraper import GoogleMapsScraper

app = Flask(__name__)

@app.route('/')
def index():
    """Renders the main page."""
    return render_template('index.html')

@app.route('/scrape')
def scrape():
    """This route will stream the scraper's results."""
    search_query = request.args.get('search_query')
    lead_quantity = int(request.args.get('lead_quantity', 50))
    deep_scrape = request.args.get('deep_scrape', 'false').lower() == 'true'

    if not search_query:
        return Response("Error: search_query is required.", status=400)

    def generate_results():
        """The generator function that runs the scraper and yields data."""
        
        # --- THIS IS THE FIX ---
        # We are forcing the scraper to run in headless (background) mode.
        scraper = GoogleMapsScraper(search_query, lead_quantity, is_headless=True)
        
        try:
            # Pass deep_scrape flag to the run method
            for item in scraper.run(deep_scrape=deep_scrape):
                try:
                    yield f"data: {json.dumps(item)}\n\n"
                except GeneratorExit:
                    print("Client connection closed. Terminating scrape.")
                    break
        except Exception as e:
            print(f"An error occurred during scraping: {e}")
            error_message = {"error": "An error occurred during the scraping process."}
            yield f"data: {json.dumps(error_message)}\n\n"
        finally:
            print("Scraping process finished or was terminated.")
            yield "event: done\ndata: {}\n\n"

    return Response(stream_with_context(generate_results()), mimetype='text/event-stream')

if __name__ == '__main__':
    app.run(debug=True, threaded=True)