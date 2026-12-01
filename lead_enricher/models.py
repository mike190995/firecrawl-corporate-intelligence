from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime

class CompanyInput(BaseModel):
    name: str = Field(description="Company or organization name")
    domain: Optional[str] = Field(default=None, description="Official website URL or root domain")
    industry: Optional[str] = Field(default=None, description="Industry or sector")
    country: Optional[str] = Field(default=None, description="Country or geographic focus")
    location: Optional[str] = Field(default=None, description="City, state, or regional location")
    brand_keywords: Optional[List[str]] = Field(default_factory=list, description="Sub-brands or subsidiaries to target")
    custom_metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Custom metadata preserved across pipeline")

class ContactInfo(BaseModel):
    emails: List[str] = Field(default_factory=list, description="Direct or associated email addresses")
    phone_numbers: List[str] = Field(default_factory=list, description="Direct or departmental phone numbers")
    linkedin_url: Optional[str] = Field(default=None, description="Personal LinkedIn profile URL")
    twitter_url: Optional[str] = Field(default=None, description="Twitter / X profile URL")
    corporate_profile_url: Optional[str] = Field(default=None, description="URL of leadership page or corporate bio")

class DecisionMaker(BaseModel):
    name: str = Field(description="Full name of decision maker")
    title: str = Field(description="Current job title or designation")
    normalized_department: str = Field(
        default="Executive",
        description="Standardized department: Executive, Information Technology, Marketing & Communications, Brand Management, Sales, Finance, HR, Operations, Other"
    )
    brand_or_subsidiary: Optional[str] = Field(
        default=None,
        description="Brand, business unit, subsidiary, or regional division"
    )
    seniority_tier: str = Field(
        default="Manager",
        description="Hierarchy tier: Board/Owner, C-Suite/MD, VP, General Manager, Director/Head, Senior Manager, Manager"
    )
    seniority_rank_score: int = Field(
        default=30,
        description="Numeric score based on hierarchy weight for sorting"
    )
    start_year: Optional[int] = Field(
        default=None,
        description="Year joined company or appointed to current role (if mentioned in bio)"
    )
    estimated_tenure_years: Optional[float] = Field(
        default=None,
        description="Estimated years in company/role based on bio analysis"
    )
    bio_snippet: Optional[str] = Field(
        default=None,
        description="Brief background summary, qualifications, or bio excerpt"
    )
    contact: ContactInfo = Field(
        default_factory=ContactInfo,
        description="Contact channels (email, phone, LinkedIn, etc.)"
    )
    confidence_score: float = Field(
        default=0.8,
        description="Confidence score (0.0 to 1.0) on lead identity and accuracy"
    )
    source_url: Optional[str] = Field(
        default=None,
        description="Source web page where lead was discovered"
    )

class ScrapedLeadershipData(BaseModel):
    company_name: str
    brand_or_division: Optional[str] = None
    executives: List[Dict[str, Any]] = Field(default_factory=list)

class EnrichedCompany(BaseModel):
    company_name: str
    website_url: Optional[str] = None
    domain: Optional[str] = None
    description: Optional[str] = None
    industry: Optional[str] = None
    country: Optional[str] = None
    headquarters: Optional[str] = None
    general_emails: List[str] = Field(default_factory=list)
    general_phones: List[str] = Field(default_factory=list)
    social_links: Dict[str, str] = Field(default_factory=dict)
    
    # Detected brands/subsidiaries
    identified_brands: List[str] = Field(default_factory=list)
    
    # Enriched Decision Makers (sorted by seniority & tenure)
    decision_makers: List[DecisionMaker] = Field(default_factory=list)
    
    # Metrics
    total_leads_found: int = 0
    leads_by_department: Dict[str, int] = Field(default_factory=dict)
    enrichment_timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    status: str = "success" # success, partial, failed
    error_message: Optional[str] = None
