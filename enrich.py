#!/usr/bin/env python
import argparse
import logging
import sys
import io

# Force UTF-8 encoding for standard streams on Windows
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from lead_enricher.config import EnricherConfig
from lead_enricher.models import CompanyInput
from lead_enricher.pipeline import LeadEnrichmentPipeline

console = Console(highlight=False, legacy_windows=False)

def setup_logger(verbose: bool):
    log_level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S"
    )

def print_enrichment_summary(results):
    for res in results:
        console.print(f"\n[bold cyan]---------------------------------------------------------[/bold cyan]")
        console.print(f"[bold yellow]Company:[/bold yellow] [bold white]{res.company_name}[/bold white]  |  [dim]{res.website_url or 'No domain'}[/dim]")
        
        if res.identified_brands:
            console.print(f"[bold magenta]Brands/Divisions:[/bold magenta] {', '.join(res.identified_brands)}")
            
        if res.general_emails or res.general_phones:
            contacts = []
            if res.general_emails:
                contacts.append(f"Emails: {', '.join(res.general_emails[:2])}")
            if res.general_phones:
                contacts.append(f"Phones: {', '.join(res.general_phones[:2])}")
            console.print(f"[bold green]General Contacts:[/bold green] {' | '.join(contacts)}")
            
        console.print(f"[bold blue]Decision Makers Discovered ({len(res.decision_makers)}):[/bold blue]")
        
        if not res.decision_makers:
            console.print("  [dim]No key decision makers found.[/dim]")
            continue
            
        table = Table(show_header=True, header_style="bold magenta", expand=True)
        table.add_column("Name", style="bold white", width=22)
        table.add_column("Title", style="cyan", width=28)
        table.add_column("Department", style="green", width=22)
        table.add_column("Brand / Div", style="blue", width=18)
        table.add_column("Seniority Tier", style="yellow", width=20)
        table.add_column("Tenure", style="magenta", width=10)
        table.add_column("Contact / Socials", style="white", width=25)
        
        for dm in res.decision_makers:
            contact_str = ""
            if dm.contact.emails:
                contact_str += f"{dm.contact.emails[0]}\n"
            if dm.contact.phone_numbers:
                contact_str += f"{dm.contact.phone_numbers[0]}\n"
            if dm.contact.linkedin_url:
                contact_str += f"LinkedIn"
                
            tenure_str = f"{int(dm.estimated_tenure_years)} yrs" if dm.estimated_tenure_years else (f"Since {dm.start_year}" if dm.start_year else "-")
            
            table.add_row(
                dm.name,
                dm.title,
                dm.normalized_department,
                dm.brand_or_subsidiary or "-",
                dm.seniority_tier,
                tenure_str,
                contact_str.strip() or "-"
            )
            
        console.print(table)

def main():
    parser = argparse.ArgumentParser(description="Firecrawl Lead Enrichment Pipeline")
    parser.add_argument("--company", "-c", type=str, help="Single company name to enrich")
    parser.add_argument("--domain", "-d", type=str, help="Optional domain for single company")
    parser.add_argument("--country", type=str, default="TT", help="Country focus (e.g. TT, US, UK)")
    parser.add_argument("--input", "-i", type=str, help="Input CSV or JSON file containing companies")
    parser.add_argument("--output-json", "-oj", type=str, default="enriched_leads.json", help="Path to output JSON")
    parser.add_argument("--output-csv", "-oc", type=str, default="enriched_leads.csv", help="Path to output CSV")
    parser.add_argument("--departments", "-dept", type=str, help="Comma-separated target departments (e.g. 'Information Technology,Executive,Marketing')")
    parser.add_argument("--min-score", type=int, default=0, help="Minimum seniority score (e.g. 30 for Manager+)")
    parser.add_argument("--limit", "-l", type=int, default=None, help="Limit number of companies to process")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose debug logging")
    parser.add_argument("--no-cache", action="store_true", help="Disable cache")
    
    args = parser.parse_args()
    setup_logger(args.verbose)
    
    config = EnricherConfig(
        cache_enabled=not args.no_cache
    )
    pipeline = LeadEnrichmentPipeline(config=config)
    
    companies_to_process = []
    
    if args.company:
        companies_to_process.append(CompanyInput(
            name=args.company,
            domain=args.domain,
            country=args.country
        ))
    elif args.input:
        if args.input.endswith(".json"):
            companies_to_process = pipeline.ingest_from_json(args.input)
        elif args.input.endswith(".csv"):
            companies_to_process = pipeline.ingest_from_csv(args.input)
        else:
            console.print("[red]Unsupported input file format. Please provide .csv or .json[/red]")
            sys.exit(1)
    else:
        console.print("[yellow]No input provided. Running interactive test on sample company: 'Republic Bank Trinidad'[/yellow]")
        companies_to_process.append(CompanyInput(
            name="Republic Bank",
            domain="republictt.com",
            country="Trinidad & Tobago"
        ))
        
    if args.limit:
        companies_to_process = companies_to_process[:args.limit]
        
    target_depts = [d.strip() for d in args.departments.split(",")] if args.departments else None
    
    console.print(Panel(
        f"[bold green]Starting Firecrawl Lead Enrichment Pipeline[/bold green]\n"
        f"Total companies to process: {len(companies_to_process)}\n"
        f"Country focus: {args.country}\n"
        f"Target departments: {target_depts or 'All (Executive, IT, Marketing, Brand, Sales, HR, Finance)'}",
        title="Firecrawl Pipeline"
    ))
    
    results = pipeline.run(
        companies=companies_to_process,
        target_departments=target_depts,
        min_seniority_score=args.min_score
    )
    
    # Export first
    pipeline.export_to_json(results, args.output_json)
    pipeline.export_to_csv(results, args.output_csv, flatten_leads=True)
    
    # Print summary
    try:
        print_enrichment_summary(results)
    except Exception as e:
        console.print(f"[yellow]Summary table display omitted: {e}[/yellow]")
    
    console.print(f"\n[bold green]+ Pipeline completed successfully![/bold green]")
    console.print(f"JSON Output: [bold white]{args.output_json}[/bold white]")
    console.print(f"CSV Output: [bold white]{args.output_csv}[/bold white]\n")

if __name__ == "__main__":
    main()
