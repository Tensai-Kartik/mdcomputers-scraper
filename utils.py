"""
utils.py
--------
Helper utilities for data parsing, cleaning, price transformation,
and HTTP header configuration for the MDComputers Web Scraper.
"""

import re
from typing import Dict, Optional


def get_default_headers() -> Dict[str, str]:
    """
    Returns standard HTTP headers to emulate a modern web browser request.

    Returns:
        Dict[str, str]: Dictionary containing user-agent and header metadata.
    """
    return {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/125.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
    }


def clean_text(text: Optional[str]) -> str:
    """
    Cleans raw text string by removing extra whitespace, newlines, and unprintable characters.

    Args:
        text (Optional[str]): Raw input text string.

    Returns:
        str: Sanitized, whitespace-normalized string.
    """
    if not text:
        return "N/A"
    # Normalize whitespaces and newlines
    cleaned = re.sub(r"\s+", " ", text).strip()
    return cleaned if cleaned else "N/A"


def clean_price_string(price_str: Optional[str]) -> Optional[float]:
    """
    Extracts a floating point numeric value from currency strings (e.g. "₹12,499.00" -> 12499.0).

    Args:
        price_str (Optional[str]): Currency string from web page.

    Returns:
        Optional[float]: Extracted numeric price or None if parsing fails.
    """
    if not price_str:
        return None
    
    # Remove non-numeric characters except period and digits
    # Handle Indian numbering format commas (e.g., 12,499)
    cleaned = re.sub(r"[^\d.]", "", price_str)
    try:
        return float(cleaned) if cleaned else None
    except ValueError:
        return None


def calculate_discount(original_price: Optional[float], current_price: Optional[float]) -> str:
    """
    Calculates percentage discount string given original and current product prices.

    Args:
        original_price (Optional[float]): Original base price.
        current_price (Optional[float]): Current discounted selling price.

    Returns:
        str: Formatted discount percentage string (e.g., "15.5%") or "N/A".
    """
    if not original_price or not current_price or original_price <= current_price:
        return "0%"
    
    discount_pct = ((original_price - current_price) / original_price) * 100
    return f"{round(discount_pct, 1)}%"


def extract_product_id_from_url(url: str) -> str:
    """
    Extracts numerical Product ID or SKU parameter from a product URL.

    Args:
        url (str): Product detail page URL.

    Returns:
        str: Extracted product identifier or 'N/A'.
    """
    if not url:
        return "N/A"
    
    # Check for product_id query param or numerical pattern in URL path
    match = re.search(r"product_id=(\d+)", url)
    if match:
        return match.group(1)
    
    # Alternate fallback for URL slugs ending in numbers or id pattern
    match_alt = re.search(r"-(\d+)$", url.rstrip("/"))
    if match_alt:
        return match_alt.group(1)
        
    return "N/A"
