from dataclasses import dataclass, field
from typing import List, Optional
import os
from dotenv import load_dotenv

load_dotenv()

@dataclass
class EnricherConfig:
    firecrawl_api_key: str = field(default_factory=lambda: os.getenv("FIRECRAWL_API_KEY", ""))
    cache_enabled: bool = True
    cache_dir: str = ".firecrawl_cache"
    rate_limit_delay: float = 2.2  # 30 requests/min limit -> ~27 req/min safely under limit
    max_search_results: int = 5
    scrape_timeout: int = 30000
    
    # Target decision maker role categories
    target_departments: List[str] = field(default_factory=lambda: [
        "Executive",
        "Information Technology",
        "Marketing & Communications",
        "Brand Management",
        "Sales & Commercial",
        "Operations",
        "Human Resources",
        "Finance"
    ])
    
    # Seniority hierarchy weights (higher number = higher seniority)
    seniority_hierarchy: dict = field(default_factory=lambda: {
        "Board / Founder / Owner": 100,
        "C-Suite / Managing Director": 90,
        "President / Vice President": 80,
        "General Manager / Executive Director": 75,
        "Director / Head of Department": 60,
        "Senior Manager / Lead": 45,
        "Manager": 30,
        "Specialist / Officer": 15,
        "Other / Unspecified": 5
    })
