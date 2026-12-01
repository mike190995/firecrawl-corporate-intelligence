import logging
import re
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse

from lead_enricher.models import CompanyInput, EnrichedCompany, DecisionMaker, ContactInfo
from lead_enricher.firecrawl_service import FirecrawlService
from lead_enricher.hierarchy_analyzer import HierarchyAnalyzer
from lead_enricher.contact_finder import ContactFinder

logger = logging.getLogger("lead_enricher")

LEADERSHIP_SCHEMA = {
    "type": "object",
    "properties": {
        "company_name": {"type": "string"},
        "brand_or_division": {"type": "string"},
        "executives": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "title": {"type": "string"},
                    "department": {"type": "string"},
                    "brand_or_subsidiary": {"type": "string"},
                    "email": {"type": "string"},
                    "phone": {"type": "string"},
                    "linkedin": {"type": "string"},
                    "bio_snippet": {"type": "string"},
                    "appointment_or_start_year": {"type": "integer"}
                },
                "required": ["name", "title"]
            }
        }
    },
    "required": ["company_name", "executives"]
}

def normalize_person_name(name: str) -> str:
    """Removes honorifics, middle initials, and punctuation for fuzzy matching."""
    cleaned = re.sub(r'^(?:Mr\.|Mrs\.|Ms\.|Dr\.|Prof\.|Hon\.|Sir)\s+', '', name, flags=re.IGNORECASE).strip()
    # Remove single letter initials (e.g., 'Nigel M. Baptiste' -> 'Nigel Baptiste')
    parts = [p for p in re.split(r'[\s.,]+', cleaned) if len(p) > 1 or p.isalpha() and len(cleaned.split()) <= 2]
    # Keep first and last name as canonical key if 3+ parts
    if len(parts) >= 3:
        return f"{parts[0]} {parts[-1]}".lower()
    return " ".join(parts).lower()

class PersonaExtractor:
    def __init__(self, firecrawl_service: FirecrawlService):
        self.firecrawl = firecrawl_service

    def resolve_company_domain(self, company: CompanyInput) -> Optional[str]:
        if company.domain:
            url = company.domain
            if not url.startswith("http"):
                url = f"https://{url}"
            return url

        # Search for official website
        query = f'"{company.name}" official website'
        if company.country:
            query += f" {company.country}"
        if company.location:
            query += f" {company.location}"
            
        results = self.firecrawl.search(query=query, limit=3, country=company.country)
        for res in results:
            url = res.get("url", "")
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            if any(bad in domain for bad in ["facebook.com", "linkedin.com", "instagram.com", "wikipedia.org", "yellowpages"]):
                continue
            return f"{parsed.scheme}://{parsed.netloc}"
        return None

    def find_leadership_urls(self, domain_url: str, company_name: str) -> List[str]:
        leadership_urls = []
        parsed = urlparse(domain_url)
        root_domain = parsed.netloc
        
        search_query = f'site:{root_domain} ("executive team" OR "leadership team" OR "board of directors" OR "management team" OR "our team" OR "leadership")'
        results = self.firecrawl.search(query=search_query, limit=5)
        
        ignored_path_keywords = ["/blog/", "/journal/", "/news/", "/press/", "/article/", "/stories/", "/podcasts/"]
        for res in results:
            url = res.get("url", "")
            if root_domain in url:
                if not any(bad in url.lower() for bad in ignored_path_keywords):
                    leadership_urls.append(url)
                
        common_paths = [
            f"{domain_url.rstrip('/')}/about/executive-team",
            f"{domain_url.rstrip('/')}/about/management-team",
            f"{domain_url.rstrip('/')}/about/leadership",
            f"{domain_url.rstrip('/')}/about-us/our-team",
            f"{domain_url.rstrip('/')}/about-us",
            f"{domain_url.rstrip('/')}/leadership",
            f"{domain_url.rstrip('/')}/team",
            f"{domain_url.rstrip('/')}/contact-us"
        ]
        for cp in common_paths:
            if cp not in leadership_urls:
                leadership_urls.append(cp)

        return leadership_urls[:2]

    def search_targeted_personas(self, company_name: str, brand: Optional[str], country: Optional[str]) -> List[Dict[str, Any]]:
        role_queries = [
            ("Executive", f'"{company_name}" ("CEO" OR "Chief Executive" OR "Managing Director" OR "President" OR "Founder")'),
            ("Information Technology", f'"{company_name}" ("CIO" OR "CTO" OR "IT Manager" OR "Head of IT" OR "CMO" OR "Marketing Director" OR "Marketing Manager" OR "Brand Manager")')
        ]

        if brand:
            role_queries.append(
                ("Brand Management", f'"{company_name}" "{brand}" ("Brand Manager" OR "Marketing Manager" OR "Head")')
            )

        found_persona_snippets = []
        for default_dept, query in role_queries:
            if country and country.lower() not in company_name.lower():
                query += f" {country}"
            results = self.firecrawl.search(query=query, limit=3, country=country)
            for res in results:
                title = res.get("title", "")
                desc = res.get("description", "")
                url = res.get("url", "")
                found_persona_snippets.append({
                    "default_dept": default_dept,
                    "title": title,
                    "description": desc,
                    "url": url,
                    "raw_text": f"{title}\n{desc}"
                })
        return found_persona_snippets

    def enrich_company(self, company: CompanyInput) -> EnrichedCompany:
        logger.info("Enriching company: %s", company.name)
        website_url = self.resolve_company_domain(company)
        root_domain = urlparse(website_url).netloc if website_url else (company.domain or "")
        
        enriched = EnrichedCompany(
            company_name=company.name,
            website_url=website_url,
            domain=root_domain,
            industry=company.industry,
            country=company.country,
            headquarters=company.location
        )

        all_decision_makers: Dict[str, DecisionMaker] = {}
        discovered_brands = set(company.brand_keywords or [])

        # Stage 1: Official Leadership Scrape
        if website_url:
            lead_urls = self.find_leadership_urls(website_url, company.name)
            for lead_url in lead_urls:
                scraped = self.firecrawl.scrape_url(
                    url=lead_url,
                    extract_schema=LEADERSHIP_SCHEMA
                )
                
                markdown = scraped.get("markdown", "")
                if markdown:
                    emails = ContactFinder.extract_emails_from_text(markdown, domain_filter=root_domain)
                    phones = ContactFinder.extract_phones_from_text(markdown)
                    socials = ContactFinder.extract_socials_from_text(markdown)
                    
                    for em in emails:
                        if em not in enriched.general_emails:
                            enriched.general_emails.append(em)
                    for ph in phones:
                        if ph not in enriched.general_phones:
                            enriched.general_phones.append(ph)
                    for k, v in socials.items():
                        if k not in enriched.social_links:
                            enriched.social_links[k] = v

                json_data = scraped.get("json")
                if json_data and isinstance(json_data, dict):
                    executives = json_data.get("executives") or json_data.get("decision_makers") or []
                    for exec_item in executives:
                        name = (exec_item.get("name") or "").strip()
                        raw_title = (exec_item.get("title") or "").strip()
                        if not name or not raw_title or len(name) < 3 or len(name) > 60:
                            continue
                            
                        clean_name = re.sub(r'^(?:Mr\.|Mrs\.|Ms\.|Dr\.|Prof\.|Hon\.)\s+', '', name, flags=re.IGNORECASE).strip()
                        norm_key = normalize_person_name(clean_name)
                        
                        # Filter out non-person noise
                        if any(bad_word in norm_key for bad_word in ["executive team", "management team", "board member", "directors", "about us", "overview"]):
                            continue
                        
                        dept_hint = exec_item.get("department") or ""
                        brand_hint = exec_item.get("brand_or_subsidiary") or exec_item.get("brand_or_division")
                        if brand_hint:
                            discovered_brands.add(brand_hint)
                            
                        norm_dept = HierarchyAnalyzer.classify_department(raw_title, dept_hint)
                        seniority_tier, rank_score = HierarchyAnalyzer.classify_seniority(raw_title)
                        
                        bio = exec_item.get("bio_snippet") or ""
                        start_year, tenure_years = HierarchyAnalyzer.extract_tenure(bio)
                        if not start_year and exec_item.get("appointment_or_start_year"):
                            try:
                                start_year = int(exec_item.get("appointment_or_start_year"))
                                tenure_years = float(2026 - start_year)
                            except Exception:
                                pass

                        contact = ContactInfo()
                        email = exec_item.get("email")
                        if email and "@" in email:
                            contact.emails.append(email)
                        elif root_domain:
                            contact.emails = ContactFinder.generate_candidate_emails(clean_name, root_domain)
                            
                        phone = exec_item.get("phone")
                        if phone:
                            contact.phone_numbers.append(phone)
                            
                        linkedin = exec_item.get("linkedin")
                        if linkedin and "linkedin.com" in linkedin:
                            contact.linkedin_url = linkedin
                            
                        contact.corporate_profile_url = lead_url

                        dm = DecisionMaker(
                            name=clean_name,
                            title=raw_title,
                            normalized_department=norm_dept,
                            brand_or_subsidiary=brand_hint,
                            seniority_tier=seniority_tier,
                            seniority_rank_score=rank_score,
                            start_year=start_year,
                            estimated_tenure_years=tenure_years,
                            bio_snippet=bio,
                            contact=contact,
                            confidence_score=0.95,
                            source_url=lead_url
                        )
                        
                        # Merge if existing
                        if norm_key in all_decision_makers:
                            existing = all_decision_makers[norm_key]
                            if dm.seniority_rank_score > existing.seniority_rank_score:
                                existing.title = dm.title
                                existing.seniority_tier = dm.seniority_tier
                                existing.seniority_rank_score = dm.seniority_rank_score
                            if dm.bio_snippet and not existing.bio_snippet:
                                existing.bio_snippet = dm.bio_snippet
                            if dm.estimated_tenure_years and not existing.estimated_tenure_years:
                                existing.estimated_tenure_years = dm.estimated_tenure_years
                                existing.start_year = dm.start_year
                        else:
                            all_decision_makers[norm_key] = dm

        # Stage 2: Deep Persona Search
        persona_snippets = self.search_targeted_personas(company.name, list(discovered_brands)[0] if discovered_brands else None, company.country)
        for ps in persona_snippets:
            url = ps["url"]
            title_line = ps["title"]
            parts = [p.strip() for p in re.split(r'[-–|•:]', title_line)]
            if len(parts) >= 2:
                candidate_name = parts[0]
                candidate_title = parts[1]
                
                clean_name = re.sub(r'^(?:Mr\.|Mrs\.|Ms\.|Dr\.)\s+', '', candidate_name).strip()
                norm_key = normalize_person_name(clean_name)
                
                comp_name_lower = company.name.lower()
                clean_name_lower = clean_name.lower()
                if (
                    2 <= len(clean_name.split()) <= 4
                    and comp_name_lower not in clean_name_lower
                    and clean_name_lower not in comp_name_lower
                    and not any(kw in norm_key for kw in ["bank", "company", "ltd", "inc", "corp", "group", "overview", "home", "about", "team", "facebook", "instagram", "tiktok", "twitter", "services", "store", "shop"])
                ):
                    if norm_key not in all_decision_makers:
                        norm_dept = HierarchyAnalyzer.classify_department(candidate_title, ps.get("default_dept"))
                        seniority_tier, rank_score = HierarchyAnalyzer.classify_seniority(candidate_title)
                        start_year, tenure_years = HierarchyAnalyzer.extract_tenure(ps["description"])
                        
                        contact = ContactInfo()
                        if "linkedin.com/in/" in url:
                            contact.linkedin_url = url
                        if root_domain:
                            contact.emails = ContactFinder.generate_candidate_emails(clean_name, root_domain)
                            
                        dm = DecisionMaker(
                            name=clean_name,
                            title=candidate_title,
                            normalized_department=norm_dept,
                            seniority_tier=seniority_tier,
                            seniority_rank_score=rank_score,
                            start_year=start_year,
                            estimated_tenure_years=tenure_years,
                            bio_snippet=ps["description"],
                            contact=contact,
                            confidence_score=0.80,
                            source_url=url
                        )
                        all_decision_makers[norm_key] = dm

        # Stage 3: Sort & Organize
        sorted_dms = HierarchyAnalyzer.sort_decision_makers(list(all_decision_makers.values()))
        enriched.decision_makers = sorted_dms
        enriched.identified_brands = sorted(list(discovered_brands))
        enriched.total_leads_found = len(sorted_dms)
        
        dept_counts: Dict[str, int] = {}
        for dm in sorted_dms:
            dept = dm.normalized_department
            dept_counts[dept] = dept_counts.get(dept, 0) + 1
        enriched.leads_by_department = dept_counts

        return enriched
