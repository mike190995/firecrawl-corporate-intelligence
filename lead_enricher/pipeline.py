import csv
import json
import logging
import os
from typing import List, Dict, Any, Optional, Union
import pandas as pd

from lead_enricher.config import EnricherConfig
from lead_enricher.models import CompanyInput, EnrichedCompany, DecisionMaker
from lead_enricher.firecrawl_service import FirecrawlService
from lead_enricher.persona_extractor import PersonaExtractor

logger = logging.getLogger("lead_enricher")

class LeadEnrichmentPipeline:
    def __init__(self, config: Optional[EnricherConfig] = None):
        self.config = config or EnricherConfig()
        self.firecrawl_service = FirecrawlService(self.config)
        self.extractor = PersonaExtractor(self.firecrawl_service)

    def ingest_from_csv(self, filepath: str, name_col: str = "name", domain_col: Optional[str] = None, country_col: Optional[str] = None) -> List[CompanyInput]:
        logger.info("Ingesting companies from CSV: %s", filepath)
        df = pd.read_csv(filepath)
        companies: List[CompanyInput] = []
        
        # Look for matching columns dynamically if not found
        cols = {c.lower(): c for c in df.columns}
        actual_name_col = cols.get(name_col.lower()) or cols.get("company") or cols.get("company_name") or cols.get("page_name") or list(df.columns)[0]
        actual_domain_col = cols.get((domain_col or "").lower()) or cols.get("domain") or cols.get("website") or cols.get("url") or cols.get("website_url")
        actual_country_col = cols.get((country_col or "").lower()) or cols.get("country") or cols.get("location")
        
        for _, row in df.iterrows():
            c_name = str(row[actual_name_col]).strip() if pd.notna(row.get(actual_name_col)) else ""
            if not c_name or c_name == "nan":
                continue
                
            c_domain = str(row[actual_domain_col]).strip() if actual_domain_col and pd.notna(row.get(actual_domain_col)) else None
            c_country = str(row[actual_country_col]).strip() if actual_country_col and pd.notna(row.get(actual_country_col)) else None
            
            companies.append(CompanyInput(
                name=c_name,
                domain=c_domain,
                country=c_country,
                custom_metadata=row.dropna().to_dict()
            ))
            
        logger.info("Loaded %d companies from CSV.", len(companies))
        return companies

    def ingest_from_json(self, filepath: str) -> List[CompanyInput]:
        logger.info("Ingesting companies from JSON: %s", filepath)
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        companies: List[CompanyInput] = []
        items = data if isinstance(data, list) else data.get("companies", [])
        for item in items:
            if isinstance(item, str):
                companies.append(CompanyInput(name=item))
            elif isinstance(item, dict):
                companies.append(CompanyInput(
                    name=item.get("name") or item.get("company_name") or item.get("page_name", ""),
                    domain=item.get("domain") or item.get("website"),
                    industry=item.get("industry"),
                    country=item.get("country"),
                    location=item.get("location")
                ))
        return companies

    def enrich_single(self, company_input: Union[str, CompanyInput]) -> EnrichedCompany:
        if isinstance(company_input, str):
            company_input = CompanyInput(name=company_input)
        return self.extractor.enrich_company(company_input)

    def run(
        self,
        companies: List[Union[str, CompanyInput]],
        target_departments: Optional[List[str]] = None,
        min_seniority_score: int = 0,
        max_leads_per_company: Optional[int] = None
    ) -> List[EnrichedCompany]:
        """
        Runs the lead enrichment pipeline on a batch of companies.
        """
        enriched_results: List[EnrichedCompany] = []
        total = len(companies)
        
        for idx, comp in enumerate(companies, 1):
            if isinstance(comp, str):
                comp = CompanyInput(name=comp)
                
            logger.info("[%d/%d] Processing company: %s", idx, total, comp.name)
            try:
                res = self.extractor.enrich_company(comp)
                
                # Apply post-filters if specified
                filtered_dms = res.decision_makers
                if target_departments:
                    filtered_dms = [dm for dm in filtered_dms if dm.normalized_department in target_departments]
                if min_seniority_score > 0:
                    filtered_dms = [dm for dm in filtered_dms if dm.seniority_rank_score >= min_seniority_score]
                if max_leads_per_company:
                    filtered_dms = filtered_dms[:max_leads_per_company]
                    
                res.decision_makers = filtered_dms
                res.total_leads_found = len(filtered_dms)
                enriched_results.append(res)
            except Exception as e:
                logger.error("Error processing company '%s': %s", comp.name, e)
                enriched_results.append(EnrichedCompany(
                    company_name=comp.name,
                    status="failed",
                    error_message=str(e)
                ))
                
        return enriched_results

    def export_to_json(self, results: List[EnrichedCompany], filepath: str):
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        data = [r.model_dump() for r in results]
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info("Exported %d enriched companies to JSON: %s", len(results), filepath)

    def export_to_csv(self, results: List[EnrichedCompany], filepath: str, flatten_leads: bool = True):
        """
        Exports to CSV.
        If flatten_leads=True, each row is an individual decision maker lead.
        If flatten_leads=False, each row is a company with summary metrics.
        """
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        rows = []
        
        if flatten_leads:
            for c in results:
                for dm in c.decision_makers:
                    rows.append({
                        "Company": c.company_name,
                        "Website": c.website_url,
                        "Domain": c.domain,
                        "Brand / Division": dm.brand_or_subsidiary or "",
                        "Lead Name": dm.name,
                        "Job Title": dm.title,
                        "Department": dm.normalized_department,
                        "Seniority Tier": dm.seniority_tier,
                        "Seniority Score": dm.seniority_rank_score,
                        "Start Year": dm.start_year or "",
                        "Tenure (Years)": dm.estimated_tenure_years or "",
                        "Emails": "; ".join(dm.contact.emails),
                        "Phones": "; ".join(dm.contact.phone_numbers),
                        "LinkedIn": dm.contact.linkedin_url or "",
                        "Confidence Score": dm.confidence_score,
                        "Source URL": dm.source_url or "",
                        "Bio Snippet": dm.bio_snippet or ""
                    })
        else:
            for c in results:
                rows.append({
                    "Company": c.company_name,
                    "Website": c.website_url,
                    "Domain": c.domain,
                    "Industry": c.industry or "",
                    "Country": c.country or "",
                    "Total Leads Found": c.total_leads_found,
                    "Brands Identified": "; ".join(c.identified_brands),
                    "General Emails": "; ".join(c.general_emails),
                    "General Phones": "; ".join(c.general_phones),
                    "Top Decision Maker": c.decision_makers[0].name if c.decision_makers else "",
                    "Top Role": c.decision_makers[0].title if c.decision_makers else "",
                    "Enrichment Status": c.status
                })

        df = pd.DataFrame(rows)
        df.to_csv(filepath, index=False, encoding="utf-8-sig")
        logger.info("Exported CSV to: %s (%d rows)", filepath, len(rows))
