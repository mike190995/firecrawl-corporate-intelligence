import re
from datetime import datetime
from typing import Tuple, Optional, List

class HierarchyAnalyzer:
    DEPARTMENT_KEYWORDS = {
        "Executive": [
            "ceo", "chief executive", "managing director", "president", "founder", "co-founder",
            "owner", "chairman", "chairwoman", "board member", "director of the board", "principal", "executive chair"
        ],
        "Information Technology": [
            "cio", "cto", "ciso", "information officer", "technology officer", "it manager",
            "head of it", "director of it", "information technology", "software", "infrastructure",
            "digital transformation", "cybersecurity", "systems", "data governance", "engineering lead"
        ],
        "Marketing & Communications": [
            "cmo", "marketing officer", "marketing director", "marketing manager", "head of marketing",
            "communications", "public relations", "pr manager", "digital marketing", "growth",
            "advertising", "media relations"
        ],
        "Brand Management": [
            "brand manager", "head of brand", "brand director", "brand lead", "category manager",
            "product marketing manager", "brand marketing", "creative director"
        ],
        "Sales & Commercial": [
            "cro", "chief commercial officer", "sales director", "sales manager", "head of sales",
            "commercial manager", "business development", "account executive", "commercial banking",
            "retail banking", "wealth management"
        ],
        "Finance": [
            "cfo", "finance director", "financial controller", "treasurer", "treasury", "head of finance",
            "general manager finance", "planning and financial control", "accounting manager"
        ],
        "Human Resources": [
            "chro", "chief people officer", "hr director", "head of hr", "human resources",
            "people and culture", "talent acquisition", "hr manager"
        ],
        "Operations & Risk": [
            "coo", "chief operating officer", "operations manager", "head of operations",
            "enterprise risk", "compliance", "credit risk", "internal audit", "shared services"
        ],
        "Legal": [
            "general counsel", "chief legal officer", "corporate secretary", "legal director", "attorney"
        ]
    }

    SENIORITY_TIERS = [
        ("Board / Founder / Owner", 100, [
            "founder", "co-founder", "owner", "chairman", "chairwoman", "executive chair", "board member", "patron"
        ]),
        ("C-Suite / Managing Director", 90, [
            "ceo", "chief executive", "managing director", "cto", "cio", "cmo", "cfo", "coo", "chro",
            "chief officer", "chief transformation officer", "group chief"
        ]),
        ("President / Vice President", 80, [
            "president", "vice president", "group vice president", "evp", "svp", "vp"
        ]),
        ("General Manager / Executive Director", 75, [
            "general manager", "executive director", "managing partner", "country manager", "group general counsel"
        ]),
        ("Director / Head of Department", 60, [
            "director", "head of", "assistant general manager", "chief of", "principal"
        ]),
        ("Senior Manager / Lead", 45, [
            "senior manager", "lead", "team lead", "senior engineer", "senior specialist", "senior consultant"
        ]),
        ("Manager", 30, [
            "manager", "supervisor", "coordinator", "officer", "administrator"
        ]),
        ("Specialist / Officer", 15, [
            "specialist", "analyst", "associate", "consultant", "executive"
        ])
    ]

    @classmethod
    def classify_department(cls, title: str, department_hint: Optional[str] = None) -> str:
        text = f"{title or ''} {department_hint or ''}".lower()
        for dept, keywords in cls.DEPARTMENT_KEYWORDS.items():
            for kw in keywords:
                # Word boundary check for acronyms/short words
                if len(kw) <= 4:
                    if re.search(r'\b' + re.escape(kw) + r'\b', text):
                        return dept
                else:
                    if kw in text:
                        return dept
        return "Other / General Management"

    @classmethod
    def classify_seniority(cls, title: str) -> Tuple[str, int]:
        title_lower = (title or "").lower()
        for tier_name, rank_score, keywords in cls.SENIORITY_TIERS:
            for kw in keywords:
                if len(kw) <= 4:
                    if re.search(r'\b' + re.escape(kw) + r'\b', title_lower):
                        return tier_name, rank_score
                else:
                    if kw in title_lower:
                        return tier_name, rank_score
        return "Manager", 30

    @classmethod
    def extract_tenure(cls, bio_snippet: Optional[str]) -> Tuple[Optional[int], Optional[float]]:
        if not bio_snippet:
            return None, None
            
        current_year = datetime.now().year
        start_year = None
        tenure_years = None

        # Pattern: "appointed in 2016", "joined in 2012", "since 2018", "in 2015"
        year_matches = re.findall(r'\b(?:appointed|joined|started|with the company since|since|in)\s+(19\d\d|20\d\d)\b', bio_snippet, re.IGNORECASE)
        if year_matches:
            try:
                candidate_years = [int(y) for y in year_matches if 1970 <= int(y) <= current_year]
                if candidate_years:
                    start_year = min(candidate_years) # earliest joining year
                    tenure_years = float(current_year - start_year)
            except Exception:
                pass

        if tenure_years is None:
            # Pattern: "over 15 years of experience", "10+ years at"
            exp_match = re.search(r'(\d+)\+?\s*years(?:\s+of|\s+at|\s+with)?', bio_snippet, re.IGNORECASE)
            if exp_match:
                try:
                    tenure_years = float(exp_match.group(1))
                except Exception:
                    pass

        return start_year, tenure_years

    @classmethod
    def sort_decision_makers(cls, leads: list) -> list:
        """
        Sorts decision makers:
        1. Hierarchy rank score descending (higher seniority first)
        2. Tenure / Experience descending (longer served first)
        3. Name ascending
        """
        return sorted(
            leads,
            key=lambda dm: (
                -getattr(dm, "seniority_rank_score", 0),
                -(getattr(dm, "estimated_tenure_years", 0) or 0),
                getattr(dm, "name", "")
            )
        )
