"""
scraper.py
----------
Production-quality Python Web Scraper for MDComputers search results.

Usage:
    python scraper.py "external harddrive"
    python scraper.py keyboard --output output/custom_results.csv
"""

import argparse
from datetime import datetime, timezone
import logging
import os
import sys
from typing import Any, Dict, List, Optional
import urllib.parse

from bs4 import BeautifulSoup
import pandas as pd
import requests

from utils import (
    calculate_discount,
    clean_price_string,
    clean_text,
    extract_product_id_from_url,
    get_default_headers,
)

# Configure production logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("MDComputersScraper")


class MDComputersScraper:
    """
    Web scraper targeting MDComputers search listings for hardware components.
    """

    BASE_URL: str = "https://mdcomputers.in/"
    SEARCH_ENDPOINT: str = "index.php?route=product/search&search="

    def __init__(self, search_query: str, timeout: int = 15) -> None:
        """
        Initializes scraper instance with search query and network parameters.

        Args:
            search_query (str): Keyword to search for (e.g., 'external harddrive').
            timeout (int): Network request timeout in seconds.
        """
        self.search_query: str = search_query.strip()
        self.timeout: int = timeout
        self.session: requests.Session = requests.Session()
        self.session.headers.update(get_default_headers())

    def get_search_url(self) -> str:
        """
        Constructs target encoded URL for search query.

        Returns:
            str: Fully formatted search URL.
        """
        encoded_query = urllib.parse.quote_plus(self.search_query)
        return f"{self.BASE_URL}?route=product/search&search={encoded_query}"

    def fetch_search_page(self) -> Optional[str]:
        """
        Executes HTTP GET request to fetch search results HTML content.

        Returns:
            Optional[str]: HTML string response if request succeeds; None otherwise.
        """
        url = self.get_search_url()
        logger.info(f"Fetching search results from URL: {url}")

        try:
            response = self.session.get(url, timeout=self.timeout)
            
            if response.status_code == 200:
                # Check for anti-bot or Cloudflare block title
                if "Attention Required! | Cloudflare" in response.text or "Just a moment..." in response.text:
                    logger.warning("Target website returned a Cloudflare security challenge (HTTP 200/403).")
                    return None
                logger.info(f"Successfully fetched page content ({len(response.content)} bytes).")
                return response.text
            elif response.status_code == 403:
                logger.error("HTTP 403 Forbidden: Target server blocked automated HTTP request.")
                return None
            elif response.status_code == 404:
                logger.warning("HTTP 404: Search endpoint not found.")
                return None
            else:
                logger.error(f"HTTP GET failed with status code: {response.status_code}")
                return None

        except requests.exceptions.Timeout:
            logger.error(f"Network timeout exceeded ({self.timeout}s) while connecting to MDComputers.")
            return None
        except requests.exceptions.ConnectionError:
            logger.error("Failed to connect to host. Please verify internet connection.")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Unexpected network error occurred: {e}")
            return None

    def parse_product_card(self, item: BeautifulSoup) -> Dict[str, Any]:
        """
        Parses an individual product card element from search page HTML.

        Args:
            item (BeautifulSoup): BeautifulSoup element representing product container.

        Returns:
            Dict[str, Any]: Extracted product metadata fields.
        """
        # Product Title & URL
        title_tag = item.select_one(".product-name a, .caption h4 a, .right-block h4 a, h4 a")
        product_name = clean_text(title_tag.text) if title_tag else "N/A"
        product_url = title_tag.get("href", "N/A") if title_tag else "N/A"
        if product_url.startswith("//"):
            product_url = "https:" + product_url
        elif product_url.startswith("/"):
            product_url = self.BASE_URL.rstrip("/") + product_url

        # Product ID
        product_id = extract_product_id_from_url(product_url)

        # Image URL
        img_tag = item.select_one(".image img, .product-thumb img, img.img-responsive")
        image_url = "N/A"
        if img_tag:
            image_url = img_tag.get("src") or img_tag.get("data-src") or "N/A"
            if image_url.startswith("//"):
                image_url = "https:" + image_url

        # Prices & Discounts
        price_new_tag = item.select_one(".price-new, .special-price, .price .amount")
        price_old_tag = item.select_one(".price-old, .old-price")
        price_container = item.select_one(".price")

        current_price_str = price_new_tag.text if price_new_tag else (price_container.text if price_container else None)
        original_price_str = price_old_tag.text if price_old_tag else None

        current_price_num = clean_price_string(current_price_str)
        original_price_num = clean_price_string(original_price_str)

        # Fallback if no separate old price tag exists
        if not original_price_num and current_price_num:
            original_price_num = current_price_num

        discount = calculate_discount(original_price_num, current_price_num)

        # Brand / Manufacturer
        brand_tag = item.select_one(".manufacturer, .brand, [data-brand]")
        brand = clean_text(brand_tag.text) if brand_tag else "N/A"

        # Rating & Reviews
        rating_tag = item.select_one(".rating, .stars, .fa-star")
        rating = "N/A"
        if rating_tag:
            stars = rating_tag.select(".fa-star.active, .fa-star")
            if stars:
                rating = f"{len(stars)}/5"
        
        reviews_tag = item.select_one(".reviews, .review-count")
        reviews_count = clean_text(reviews_tag.text) if reviews_tag else "0"

        # Availability & Stock Status
        stock_tag = item.select_one(".stock, .availability, .out-of-stock, .in-stock")
        stock_status = clean_text(stock_tag.text) if stock_tag else "In Stock"
        availability = "Available" if "out" not in stock_status.lower() else "Out of Stock"

        # Timestamp in ISO 8601 format
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        return {
            "Product Name": product_name,
            "Current Price": f"₹{current_price_num:.2f}" if current_price_num is not None else "N/A",
            "Original Price": f"₹{original_price_num:.2f}" if original_price_num is not None else "N/A",
            "Discount": discount,
            "Brand": brand,
            "Availability": availability,
            "Product URL": product_url,
            "Image URL": image_url,
            "Rating": rating,
            "Reviews Count": reviews_count,
            "Stock Status": stock_status,
            "Product ID": product_id,
            "Search Keyword": self.search_query,
            "Timestamp": timestamp,
        }

    def parse_products(self, html_content: str) -> List[Dict[str, Any]]:
        """
        Parses search result page HTML and extracts all visible products.

        Args:
            html_content (str): HTML content of search results page.

        Returns:
            List[Dict[str, Any]]: List of extracted product dictionaries.
        """
        soup = BeautifulSoup(html_content, "lxml")
        
        # OpenCart container selectors
        product_items = soup.select(".product-layout, .product-thumb, .product-card, .right-block")
        
        if not product_items:
            logger.warning("No product containers found in the HTML content.")
            return []

        logger.info(f"Found {len(product_items)} product items. Extracting fields...")
        products: List[Dict[str, Any]] = []
        for item in product_items:
            try:
                product_data = self.parse_product_card(item)
                # Only include valid product items with titles
                if product_data["Product Name"] != "N/A":
                    products.append(product_data)
            except Exception as parse_err:
                logger.error(f"Error parsing product item: {parse_err}")
                continue

        logger.info(f"Successfully extracted {len(products)} products.")
        return products

    def save_to_csv(self, products: List[Dict[str, Any]], output_path: str) -> bool:
        """
        Exports collected product listings into a formatted CSV file.

        Args:
            products (List[Dict[str, Any]]): List of parsed product metadata dictionaries.
            output_path (str): Target output file path.

        Returns:
            bool: True if export succeeded, False otherwise.
        """
        if not products:
            logger.warning("No products to export to CSV.")
            return False

        try:
            # Ensure output directory exists
            output_dir = os.path.dirname(output_path)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir, exist_ok=True)

            df = pd.DataFrame(products)
            df.to_csv(output_path, index=False, encoding="utf-8")
            logger.info(f"Successfully exported {len(products)} products to CSV: {output_path}")
            return True

        except Exception as export_err:
            logger.error(f"Failed to export CSV: {export_err}")
            return False

    def run(self, output_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Executes full scraping pipeline: fetch, parse, and export.

        Args:
            output_path (Optional[str]): Path to save CSV file.

        Returns:
            List[Dict[str, Any]]: List of scraped products.
        """
        if output_path is None:
            output_path = os.path.join("output", "results.csv")

        logger.info(f"Starting scraping pipeline for search term: '{self.search_query}'")
        html_content = self.fetch_search_page()

        if not html_content:
            logger.warning("Scraping pipeline finished without HTML content (blocked or unavailable).")
            return []

        products = self.parse_products(html_content)
        if products:
            self.save_to_csv(products, output_path)
        else:
            logger.warning(f"No products found for search term: '{self.search_query}'")

        return products


def main() -> None:
    """
    CLI Entrypoint parsing arguments and initiating scraper execution.
    """
    parser = argparse.ArgumentParser(
        description="Production Python Web Scraper for MDComputers search results."
    )
    parser.add_argument(
        "query",
        type=str,
        nargs="?",
        default="external harddrive",
        help="Search term to scrape (e.g. 'external harddrive', 'ssd', 'keyboard', 'graphics card')",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        default=os.path.join("output", "results.csv"),
        help="Destination CSV file path (default: output/results.csv)",
    )

    args = parser.parse_args()

    scraper = MDComputersScraper(search_query=args.query)
    results = scraper.run(output_path=args.output)
    logger.info(f"Pipeline complete. Extracted {len(results)} items.")


if __name__ == "__main__":
    main()
