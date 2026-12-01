# Firecrawl Corporate Intelligence — Autonomous B2B Executive Discovery & Enrichment Engine

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Firecrawl](https://img.shields.io/badge/Crawler-Firecrawl_API-FF4F00?style=flat-square)](https://firecrawl.dev)
[![Crawl4AI](https://img.shields.io/badge/Crawler-Crawl4AI_Async-009688?style=flat-square)](https://github.com/unclecode/crawl4ai)
[![Pydantic](https://img.shields.io/badge/Validation-Pydantic_v2-E92063?style=flat-square&logo=pydantic&logoColor=white)](https://pydantic.dev)
[![Rich](https://img.shields.io/badge/CLI-Rich_Terminal-1E88E5?style=flat-square)](https://rich.readthedocs.io)

**Firecrawl Corporate Intelligence** is an enterprise data-extraction and decision-maker enrichment engine. It combines the **Firecrawl API** and asynchronous **Crawl4AI** headless browsing to transform raw company names or root domains into structured, verified executive leadership rosters with direct contact channels (WhatsApp, direct email, phone) and marketing tech-stack fingerprints.

---

### The Executive Data Scarcity Problem

In B2B sales development and private market intelligence:
1. **Generic Catch-Alls Kill Conversion:** Standard web scrapers extract `info@` and `contact@` addresses that route to unmonitored mailboxes, yielding sub-1% outreach response rates.
2. **Fragmented Corporate Structures:** In regional economies and private mid-market enterprises, executive leadership data is rarely centralized on LinkedIn. Instead, decision-makers are dispersed across `/about`, `/our-team`, annual reports, press releases, and subsidiary registries.
3. **Dialect & Regional Messaging Disconnect:** Commercial communication in regions like the Caribbean, Latin America, and parts of Europe predominantly occurs over **WhatsApp**, not cold email. Scrapers lacking phone normalization or direct `wa.me` resolution miss the primary conversion channel.

---

### Architectural Solution & Data Flow

```mermaid
flowchart TD
    subgraph Ingestion ["Ingestion & Normalization"]
        InputCSV["Target List (CSV / JSON)"] --> IngestPipeline["LeadEnrichmentPipeline"]
        TargetURL["Single URL / Domain"] --> IngestPipeline
    end

    subgraph DualCrawler ["Dual-Mode Crawler Engine"]
        IngestPipeline -->|"Cloud Extraction"| FirecrawlSvc["Firecrawl Service (Rate-Limited API)"]
        IngestPipeline -->|"Local Headless Browser"| Crawl4AISvc["Crawl4AI Async Crawler (Zero-Token DOM)"]
        FirecrawlSvc --> Cache["Disk Cache Manager (.firecrawl_cache)"]
    end

    subgraph IntelligenceCore ["Intelligence & Persona Engine"]
        FirecrawlSvc --> Extractor["PersonaExtractor"]
        Crawl4AISvc --> Extractor
        Extractor --> Hierarchy["Hierarchy Analyzer (8-Tier Seniority Scoring)"]
        Extractor --> TechStack["Tech Stack & Ad Signal Fingerprinter (Meta, GA4, CMS)"]
        Extractor --> ContactNormalizer["Channel Normalizer (E.164 & WhatsApp wa.me links)"]
    end

    subgraph Output ["Validated Intelligence Deliverables"]
        Hierarchy --> Pydantic["Pydantic EnrichedCompany Model"]
        TechStack --> Pydantic
        ContactNormalizer --> Pydantic
        Pydantic --> RichCLI["Rich Terminal Visualizer (enrich.py)"]
        Pydantic --> JSONCSV["Structured JSON & CSV Export"]
        Pydantic --> Dashboard["Executive Lead Dashboard (dashboard.html)"]
    end
```

---

### Core Technical Capabilities

#### 1. 8-Tier Seniority & Tenure Scoring Algorithm
The engine evaluates discovered roles and assigns deterministic seniority scores, prioritizing key stakeholders over general staff:
- **Board / Founder / Owner:** Weight 100
- **C-Suite / Managing Director:** Weight 90
- **President / Vice President:** Weight 80
- **General Manager / Executive Director:** Weight 75
- **Director / Head of Department:** Weight 60
- **Senior Manager / Lead:** Weight 45
- **Manager:** Weight 30
- **Specialist / Officer:** Weight 15

Additionally, natural language bio extraction parses appointment dates to calculate estimated tenure and stability in current roles.

#### 2. Dual-Mode Extraction Engine
- **Firecrawl API Mode:** Leverages Firecrawl's cloud infrastructure for JavaScript-rendered SPAs, deep page mapping, and LLM-ready markdown extraction. Features built-in rate-limiting delays and exponential backoff to respect service quotas.
- **Crawl4AI Local Mode:** Completely token-free, running on local Chromium via Playwright. Autonomously traverses `/about`, `/team`, `/leadership`, and `/contact` subpages at zero inference cost.

#### 3. Channel & Ad Footprint Fingerprinting
- **Direct Messaging Resolution:** Detects local number formats (e.g. Trinidad & Tobago `+1-868`), converts landlines vs mobile numbers, and constructs direct WhatsApp click-to-chat links (`https://wa.me/1868XXXXXXX`).
- **Marketing Stack Detection:** Identifies Meta Pixel tags, Google Analytics 4 (GA4) measurement IDs, and CMS signatures (WordPress, Shopify, Webflow, Wix) to qualify high-intent advertising spend.

---

### Project Structure

```
├── lead_enricher/
│   ├── cache.py              # SHA256 hashed disk cache manager
│   ├── config.py             # Rate limit settings, hierarchy weights & target depts
│   ├── contact_finder.py     # Regex patterns for direct emails, phones & social links
│   ├── firecrawl_service.py  # Firecrawl client wrapper with retry & backoff
│   ├── hierarchy_analyzer.py # Role classification & seniority scoring
│   ├── models.py             # Pydantic v2 schemas (CompanyInput, DecisionMaker, etc.)
│   ├── persona_extractor.py  # Structured executive bio extraction
│   └── pipeline.py           # Multi-entity ingestion & batch runner
├── crawl4ai_lead_enricher.py # Asynchronous local browser crawler & tech fingerprinter
├── enrich.py                 # Rich CLI terminal entrypoint with color-coded tables
├── generate_dashboard.py     # Standalone executive intelligence dashboard generator
├── sample_companies.csv      # Synthetic benchmark target dataset
├── sample_companies.json     # Synthetic structured JSON target dataset
└── requirements.txt          # Production dependencies
```

---

### Quick Start

#### 1. Clone & Setup Environment
```bash
git clone https://github.com/mike190995/firecrawl-corporate-intelligence.git
cd firecrawl-corporate-intelligence

python -m venv venv
# Windows:
.\venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
playwright install
```

#### 2. Configure Credentials
```bash
cp .env.example .env
# Edit .env with your FIRECRAWL_API_KEY
```

#### 3. Run Interactive Terminal Enrichment
```bash
# Enrich companies from sample CSV
python enrich.py --csv sample_companies.csv

# Enrich a single target company
python enrich.py --company "Apex Logistics Ltd" --domain "https://example.com"
```

#### 4. Run Asynchronous Crawl4AI Pipeline
```bash
# High-speed local headless crawl with tech stack fingerprinting
python crawl4ai_lead_enricher.py --csv sample_companies.csv --limit 5
```

#### 5. Generate Executive Intelligence Dashboard
```bash
python generate_dashboard.py --input sample_companies.csv --output dashboard.html
# Open dashboard.html in your browser
```

---

<div align="center">
  <sub>Architected for enterprise lead discovery, verified channel resolution, and zero data leakage.</sub>
</div>
