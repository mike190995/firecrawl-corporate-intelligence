import hashlib
import json
import os
import time
from typing import Any, Optional

class CacheManager:
    def __init__(self, cache_dir: str = ".firecrawl_cache", enabled: bool = True, ttl_days: int = 7):
        self.cache_dir = cache_dir
        self.enabled = enabled
        self.ttl_seconds = ttl_days * 86400
        if self.enabled:
            os.makedirs(self.cache_dir, exist_ok=True)
            
    def _key_to_filename(self, key: str) -> str:
        hashed = hashlib.sha256(key.encode("utf-8")).hexdigest()
        return os.path.join(self.cache_dir, f"{hashed}.json")
        
    def get(self, key: str) -> Optional[Any]:
        if not self.enabled:
            return None
        filepath = self._key_to_filename(key)
        if not os.path.exists(filepath):
            return None
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            cached_at = data.get("_cached_at", 0)
            if time.time() - cached_at > self.ttl_seconds:
                return None
            return data.get("payload")
        except Exception:
            return None

    def set(self, key: str, payload: Any):
        if not self.enabled:
            return
        filepath = self._key_to_filename(key)
        try:
            data = {
                "_key": key,
                "_cached_at": time.time(),
                "payload": payload
            }
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
