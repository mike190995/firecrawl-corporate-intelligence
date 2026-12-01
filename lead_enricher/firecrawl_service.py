import logging
import re
import time
from typing import Any, Dict, List, Optional
from firecrawl import FirecrawlApp
from lead_enricher.cache import CacheManager
from lead_enricher.config import EnricherConfig

logger = logging.getLogger("lead_enricher")

class FirecrawlService:
    def __init__(self, config: Optional[EnricherConfig] = None):
        self.config = config or EnricherConfig()
        if not self.config.firecrawl_api_key:
            logger.warning("No FIRECRAWL_API_KEY found. Firecrawl calls may fail unless authenticated.")
        
        self.app = FirecrawlApp(api_key=self.config.firecrawl_api_key) if self.config.firecrawl_api_key else FirecrawlApp()
        self.cache = CacheManager(cache_dir=self.config.cache_dir, enabled=self.config.cache_enabled)

    def _execute_with_retry(self, fn, *args, max_retries: int = 3, **kwargs):
        """Executes a Firecrawl API call with rate limit detection and backoff."""
        for attempt in range(max_retries):
            time.sleep(self.config.rate_limit_delay)
            try:
                return fn(*args, **kwargs)
            except Exception as e:
                err_str = str(e)
                if "Rate Limit Exceeded" in err_str or "rate limit" in err_str.lower() or "429" in err_str:
                    wait_sec = 12
                    match = re.search(r'retry after (\d+)s', err_str, re.IGNORECASE)
                    if match:
                        wait_sec = int(match.group(1)) + 2
                    logger.warning(
                        "Firecrawl Rate Limit hit (attempt %d/%d). Backing off for %ds...",
                        attempt + 1, max_retries, wait_sec
                    )
                    time.sleep(wait_sec)
                else:
                    raise e
        # Final attempt
        return fn(*args, **kwargs)

    def search(self, query: str, limit: int = 5, country: Optional[str] = None) -> List[Dict[str, Any]]:
        cache_key = f"search::{query}::{limit}::{country}"
        cached = self.cache.get(cache_key)
        if cached is not None:
            logger.debug("Cache hit for search query: %s", query)
            return cached

        logger.info("Executing Firecrawl search: '%s'", query)
        
        try:
            kwargs: Dict[str, Any] = {"limit": limit}
            if country:
                kwargs["country"] = country
                
            res = self._execute_with_retry(self.app.search, query=query, **kwargs)
            results = []
            web_items = getattr(res, "web", []) or []
            for item in web_items:
                results.append({
                    "url": getattr(item, "url", ""),
                    "title": getattr(item, "title", ""),
                    "description": getattr(item, "description", ""),
                    "position": getattr(item, "position", 0)
                })
            self.cache.set(cache_key, results)
            return results
        except Exception as e:
            logger.error("Firecrawl search error for query '%s': %s", query, e)
            return []

    def scrape_url(
        self,
        url: str,
        extract_schema: Optional[Dict[str, Any]] = None,
        formats: Optional[List[Any]] = None
    ) -> Dict[str, Any]:
        schema_hash = str(hash(str(extract_schema))) if extract_schema else "none"
        cache_key = f"scrape::{url}::{schema_hash}"
        cached = self.cache.get(cache_key)
        if cached is not None:
            logger.debug("Cache hit for scrape url: %s", url)
            return cached

        logger.info("Scraping URL via Firecrawl: %s", url)

        try:
            scrape_formats: List[Any] = formats or ["markdown", "links"]
            if extract_schema:
                scrape_formats.append({"type": "json", "schema": extract_schema})
                
            doc = self._execute_with_retry(
                self.app.scrape,
                url=url,
                formats=scrape_formats,
                timeout=self.config.scrape_timeout
            )
            
            extracted_json = getattr(doc, "json", None) or getattr(doc, "extract", None)
            markdown_content = getattr(doc, "markdown", "") or ""
            metadata = getattr(doc, "metadata", {}) or {}
            links = getattr(doc, "links", []) or []

            payload = {
                "url": url,
                "markdown": markdown_content,
                "json": extracted_json,
                "metadata": metadata if isinstance(metadata, dict) else {},
                "links": links
            }
            self.cache.set(cache_key, payload)
            return payload
        except Exception as e:
            logger.error("Firecrawl scrape error for url '%s': %s", url, e)
            return {"url": url, "markdown": "", "json": None, "metadata": {}, "links": [], "error": str(e)}

    def map_domain(self, domain_url: str) -> List[str]:
        cache_key = f"map::{domain_url}"
        cached = self.cache.get(cache_key)
        if cached is not None:
            return cached

        logger.info("Mapping domain via Firecrawl: %s", domain_url)

        try:
            res = self._execute_with_retry(self.app.map, url=domain_url)
            links = getattr(res, "links", []) or []
            self.cache.set(cache_key, links)
            return links
        except Exception as e:
            logger.warning("Firecrawl map error for '%s': %s", domain_url, e)
            return []
