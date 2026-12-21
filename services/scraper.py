import logging
import requests
from services.document_processor import extract_text_from_html

logger = logging.getLogger(__name__)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (compatible; askKBT-CollegePortal/1.0; +https://kbtcoe.org/)'
}


def fetch_official_page(url: str, timeout: int = 15) -> dict | None:
    """Fetch and clean text from an official kbtcoe.org HTML page."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        if resp.status_code != 200:
            logger.warning('Skipping %s (HTTP %s)', url, resp.status_code)
            return None
        title, text = extract_text_from_html(resp.text)
        if len(text) < 80:
            return None
        return {
            'url': resp.url,
            'title': title,
            'text': text,
        }
    except Exception as exc:
        logger.warning('Failed to fetch %s: %s', url, exc)
        return None
