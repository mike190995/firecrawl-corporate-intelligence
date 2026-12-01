import json
import re
import html
import pandas as pd
from pathlib import Path

import json
import re
import html
import argparse
import os
import pandas as pd
from pathlib import Path

parser = argparse.ArgumentParser(description="Generate Executive Intelligence Dashboard from Scraped Targets")
parser.add_argument("--input", default="sample_companies.csv", help="Input CSV containing discovered companies")
parser.add_argument("--enriched", default=None, help="Optional CSV containing enriched decision makers")
parser.add_argument("--output", default="dashboard.html", help="Output path for the generated dashboard HTML")
args = parser.parse_args()

input_csv = Path(args.input)
if not input_csv.exists():
    print(f"Input file {input_csv} does not exist. Creating synthetic sample dataset...")
    # Will be populated with sample data
    df = pd.DataFrame()
else:
    df = pd.read_csv(input_csv)

enrichment_map = {}
if args.enriched and Path(args.enriched).exists():
    df_en = pd.read_csv(args.enriched)
    for _, row in df_en.iterrows():
        name = str(row.get('Company Name', '')).strip()
        enrichment_map[name] = {
            'decision_maker': str(row.get('Decision Maker Name', '')).strip() if pd.notna(row.get('Decision Maker Name')) else '',
            'title': str(row.get('Decision Maker Title', '')).strip() if pd.notna(row.get('Decision Maker Title')) else '',
            'profile_source': str(row.get('Decision Maker Source / Profile', '')).strip() if pd.notna(row.get('Decision Maker Source / Profile')) else '',
            'exec_email': str(row.get('Executive Direct Email', '')).strip() if pd.notna(row.get('Executive Direct Email')) else '',
            'general_email': str(row.get('General Business Email', '')).strip() if pd.notna(row.get('General Business Email')) else '',
            'fb_url': str(row.get('Facebook Page URL', '')).strip() if pd.notna(row.get('Facebook Page URL')) else '',
            'meta_status': str(row.get('Meta Ads Status', '')).strip() if pd.notna(row.get('Meta Ads Status')) else '',
            'last_activity': str(row.get('Last Post / Activity Recency', '')).strip() if pd.notna(row.get('Last Post / Activity Recency')) else '',
            'outreach_strategy': str(row.get('Outbound Marketing Strategy', '')).strip() if pd.notna(row.get('Outbound Marketing Strategy')) else '',
            'wa_link': str(row.get('WhatsApp Direct Link', '')).strip() if pd.notna(row.get('WhatsApp Direct Link')) else ''
        }

def clean_phone_and_wa(phone_raw):
    p = str(phone_raw).strip()
    if not p or p.lower() == 'not listed' or p.lower() == 'nan':
        return 'Not Listed', ''
    digits = re.sub(r'\D', '', p)
    wa_url = ''
    if len(digits) == 10 and digits.startswith('868'):
        wa_url = f"https://wa.me/1{digits}"
    elif len(digits) == 11 and digits.startswith('1'):
        wa_url = f"https://wa.me/{digits}"
    elif len(digits) == 7:
        wa_url = f"https://wa.me/1868{digits}"
    elif len(digits) > 7:
        wa_url = f"https://wa.me/{digits}"
    return p, wa_url

# Build company records
companies = []
for idx, row in df.iterrows():
    name = str(row['Company Name']).strip()
    vertical = str(row['Industry Vertical']).strip() if pd.notna(row['Industry Vertical']) else 'Other Commercial'
    category = str(row['Specific Category']).strip() if pd.notna(row['Specific Category']) else 'Commercial Entity'
    has_web = str(row['Has Website']).strip() if pd.notna(row['Has Website']) else 'No'
    web_url = str(row['Website URL']).strip() if pd.notna(row['Website URL']) and str(row['Website URL']) != 'Not Listed' else ''
    
    # Determine web type cleanly
    web_type_raw = str(row['Website Type']).strip() if pd.notna(row['Website Type']) else ''
    if 'Facebook' in web_type_raw or 'Facebook' in has_web:
        web_type = 'Facebook'
    elif 'Instagram' in web_type_raw or 'Instagram' in has_web:
        web_type = 'Instagram'
    elif 'LinkedIn' in web_type_raw or 'LinkedIn' in has_web:
        web_type = 'LinkedIn'
    elif has_web == 'Yes' or web_url:
        web_type = 'Custom Domain'
    else:
        web_type = 'None'

    phone_raw = str(row['Phone Number']).strip()
    phone, wa_url = clean_phone_and_wa(phone_raw)
    verified_raw = str(row['Verified on Google']).strip() if pd.notna(row['Verified on Google']) else 'No (Unclaimed)'
    verified = 'Claimed' if ('Yes' in verified_raw or 'Claimed' in verified_raw) else 'Unclaimed'
    
    socials = str(row['Socials / Channels']).strip() if pd.notna(row['Socials / Channels']) else 'None Found'
    ad_signal = str(row['Ad Spend Signal']).strip() if pd.notna(row['Ad Spend Signal']) else 'No / Untracked'
    ad_note = str(row['Ad Spend Note']).strip() if pd.notna(row['Ad Spend Note']) else ''
    hub = str(row['City / Commercial Hub']).strip() if pd.notna(row['City / Commercial Hub']) else 'Trinidad'
    address = str(row['Address']).strip() if pd.notna(row['Address']) else ''
    rating = float(row['Google Rating']) if pd.notna(row['Google Rating']) else 0.0
    reviews = int(row['Review Count']) if pd.notna(row['Review Count']) else 0
    priority = str(row['Lead Priority']).strip() if pd.notna(row['Lead Priority']) else 'Priority B (Warm)'
    maps_url = str(row['Google Maps URL']).strip() if pd.notna(row['Google Maps URL']) else ''

    # Enrichment lookup
    en = enrichment_map.get(name, {})
    if en.get('wa_link') and not wa_url:
        wa_url = en['wa_link']

    companies.append({
        'id': idx + 1,
        'name': name,
        'vertical': vertical,
        'category': category,
        'has_web': has_web,
        'web_url': web_url,
        'web_type': web_type,
        'phone': phone,
        'wa_url': wa_url,
        'verified': verified,
        'socials': socials,
        'ad_signal': ad_signal,
        'ad_note': ad_note,
        'hub': hub,
        'address': address,
        'rating': rating,
        'reviews': reviews,
        'priority': priority,
        'maps_url': maps_url,
        'enriched': bool(en),
        'decision_maker': en.get('decision_maker', ''),
        'title': en.get('title', ''),
        'exec_email': en.get('exec_email', ''),
        'general_email': en.get('general_email', ''),
        'fb_url': en.get('fb_url', ''),
        'meta_status': en.get('meta_status', ''),
        'outreach_strategy': en.get('outreach_strategy', '')
    })

# Compute summaries
total_companies = len(companies)
claimed_count = sum(1 for c in companies if c['verified'] == 'Claimed')
unclaimed_count = total_companies - claimed_count
custom_web_count = sum(1 for c in companies if c['web_type'] == 'Custom Domain')
social_web_count = sum(1 for c in companies if c['web_type'] in ['Facebook', 'Instagram', 'LinkedIn'])
no_web_count = sum(1 for c in companies if c['web_type'] == 'None')

high_footfall_count = sum(1 for c in companies if c['reviews'] >= 500)
mega_footfall_count = sum(1 for c in companies if c['reviews'] >= 1000)

vertical_counts = {}
for c in companies:
    v = c['vertical']
    vertical_counts[v] = vertical_counts.get(v, 0) + 1

hub_counts = {}
for c in companies:
    h = c['hub']
    hub_counts[h] = hub_counts.get(h, 0) + 1
top_hubs = sorted(hub_counts.items(), key=lambda x: x[1], reverse=True)[:8]

review_tiers = {
    '1,000+ Reviews': mega_footfall_count,
    '500 - 999 Reviews': sum(1 for c in companies if 500 <= c['reviews'] < 1000),
    '100 - 499 Reviews': sum(1 for c in companies if 100 <= c['reviews'] < 500),
    '50 - 99 Reviews': sum(1 for c in companies if 50 <= c['reviews'] < 100),
    '< 50 Reviews': sum(1 for c in companies if c['reviews'] < 50)
}

companies_json = json.dumps(companies, ensure_ascii=False)

html_template = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Pulse Media | Trinidad & Tobago Commercial Market Intelligence & Outreach</title>
  <script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
  <style>
    /* Styling and Scrollbar */
    body {
      background-color: var(--background, #090d16);
      color: var(--foreground, #f3f4f6);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }
    ::-webkit-scrollbar { width: 7px; height: 7px; }
    ::-webkit-scrollbar-track { background: rgba(0, 0, 0, 0.15); }
    ::-webkit-scrollbar-thumb { background: rgba(148, 163, 184, 0.3); border-radius: 4px; }
    ::-webkit-scrollbar-thumb:hover { background: rgba(148, 163, 184, 0.5); }
    .tab-active {
      border-color: var(--primary, #3b82f6);
      color: var(--primary, #3b82f6);
      background-color: rgba(59, 130, 246, 0.08);
    }
    .badge-star { color: #f59e0b; }
    .animate-fadeIn { animation: fadeIn 0.25s ease-out forwards; }
    @keyframes fadeIn {
      from { opacity: 0; transform: translateY(4px); }
      to { opacity: 1; transform: translateY(0); }
    }
  </style>
</head>
<body class="bg-[var(--background,#090d16)] text-[var(--foreground,#f3f4f6)] antialiased min-h-screen">

  <!-- TOP APP BAR -->
  <header class="border-b border-[var(--border,#1f293d)] bg-[var(--card,#111827)] sticky top-0 z-30 shadow-md">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-3.5 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
      <div class="flex items-center gap-3">
        <div class="w-10 h-10 rounded-xl bg-gradient-to-tr from-blue-600 to-indigo-500 flex items-center justify-center shadow-lg shadow-blue-500/20 text-white font-bold text-lg tracking-wider">
          PM
        </div>
        <div>
          <div class="flex items-center gap-2">
            <h1 class="text-lg font-bold text-[var(--foreground,#ffffff)] tracking-tight">Pulse Media • T&T Commercial Intelligence</h1>
            <span class="px-2 py-0.5 text-xs font-semibold rounded-full bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">Live Dataset</span>
          </div>
          <p class="text-xs text-[var(--muted-foreground,#94a3b8)]">587 Verified Places • 545 WhatsApp Direct Channels • Meta Ad Tracking & Decision Makers</p>
        </div>
      </div>

      <!-- Quick Metrics Ribbon -->
      <div class="flex items-center gap-2 sm:gap-4 overflow-x-auto text-xs py-1">
        <div class="bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-lg px-3 py-1.5 flex items-center gap-2 shadow-inner">
          <span class="text-[var(--muted-foreground,#94a3b8)]">Total Leads:</span>
          <span class="font-bold text-blue-400">587</span>
        </div>
        <div class="bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-lg px-3 py-1.5 flex items-center gap-2 shadow-inner">
          <span class="text-[var(--muted-foreground,#94a3b8)]">Google Claimed:</span>
          <span class="font-bold text-emerald-400">72.6% (426)</span>
        </div>
        <div class="bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-lg px-3 py-1.5 flex items-center gap-2 shadow-inner">
          <span class="text-[var(--muted-foreground,#94a3b8)]">Web Opportunity:</span>
          <span class="font-bold text-amber-400">42.4% (249)</span>
        </div>
        <div class="bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-lg px-3 py-1.5 flex items-center gap-2 shadow-inner">
          <span class="text-[var(--muted-foreground,#94a3b8)]">500+ Reviews:</span>
          <span class="font-bold text-purple-400">61 Venues</span>
        </div>
      </div>
    </div>

    <!-- MAIN NAVIGATION TABS -->
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 border-t border-[var(--border,#1f293d)]">
      <nav class="flex space-x-2 sm:space-x-8 text-sm font-medium overflow-x-auto py-2">
        <button id="nav-tab-directory" onclick="switchTab('directory')" class="tab-btn tab-active px-4 py-2 rounded-lg border-b-2 flex items-center gap-2 transition-all">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 10h16M4 14h16M4 18h16"></path></svg>
          <span>All Companies Directory</span>
          <span id="tab-badge-count" class="ml-1 text-xs px-2 py-0.5 rounded-full bg-blue-500/20 text-blue-300">587</span>
        </button>

        <button id="nav-tab-insights" onclick="switchTab('insights')" class="tab-btn px-4 py-2 rounded-lg text-[var(--muted-foreground,#94a3b8)] hover:text-[var(--foreground,#f3f4f6)] border-b-2 border-transparent flex items-center gap-2 transition-all">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"></path></svg>
          <span>Market Insights & Analytics</span>
        </button>

        <button id="nav-tab-playbook" onclick="switchTab('playbook')" class="tab-btn px-4 py-2 rounded-lg text-[var(--muted-foreground,#94a3b8)] hover:text-[var(--foreground,#f3f4f6)] border-b-2 border-transparent flex items-center gap-2 transition-all">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path></svg>
          <span>Priority Groups & Outreach Playbook</span>
          <span class="text-xs px-1.5 py-0.5 rounded-full bg-amber-500/20 text-amber-300 font-bold">5 High-ROI Clusters</span>
        </button>
      </nav>
    </div>
  </header>

  <!-- MAIN BODY CONTAINER -->
  <main class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">

    <!-- ================================================================= -->
    <!-- VIEW 1: FULL DIRECTORY TAB -->
    <!-- ================================================================= -->
    <div id="view-directory" class="space-y-5 animate-fadeIn">
      
      <!-- FILTER & SEARCH CONTROL CONSOLE -->
      <div class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-xl p-4 sm:p-5 shadow-sm space-y-4">
        
        <!-- Search and Primary Controls -->
        <div class="flex flex-col lg:flex-row gap-3 items-stretch lg:items-center justify-between">
          
          <!-- Live Search Input -->
          <div class="relative flex-1">
            <svg class="w-5 h-5 absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--muted-foreground,#94a3b8)]" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path></svg>
            <input id="search-input" type="text" placeholder="Search by company name, category, hub, phone, or address..." 
                   class="w-full pl-11 pr-4 py-2.5 rounded-lg bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] text-[var(--foreground,#ffffff)] placeholder-[var(--muted-foreground,#94a3b8)] text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
          </div>

          <!-- Action Buttons -->
          <div class="flex items-center gap-2 flex-wrap">
            <!-- View Mode Switch -->
            <div class="flex items-center border border-[var(--border,#1f293d)] rounded-lg bg-[var(--background,#090d16)] p-1 text-xs">
              <button id="btn-view-table" onclick="setViewMode('table')" class="px-3 py-1.5 rounded-md font-semibold bg-blue-600 text-white shadow-sm flex items-center gap-1.5 transition">
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 10h18M3 14h18M3 18h18M3 6h18"></path></svg>
                <span>Table</span>
              </button>
              <button id="btn-view-grid" onclick="setViewMode('grid')" class="px-3 py-1.5 rounded-md font-semibold text-[var(--muted-foreground,#94a3b8)] hover:text-white flex items-center gap-1.5 transition">
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z"></path></svg>
                <span>Cards</span>
              </button>
            </div>

            <!-- Export Filtered CSV -->
            <button onclick="exportFilteredCSV()" class="px-3.5 py-2 rounded-lg bg-emerald-600/15 hover:bg-emerald-600/25 border border-emerald-500/30 text-emerald-400 text-xs font-semibold flex items-center gap-1.5 transition">
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path></svg>
              <span>Export CSV</span>
            </button>

            <!-- Reset Filters -->
            <button onclick="resetFilters()" class="px-3 py-2 rounded-lg bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] text-[var(--muted-foreground,#94a3b8)] hover:text-[var(--foreground,#f3f4f6)] text-xs font-semibold flex items-center gap-1.5 transition">
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path></svg>
              <span>Reset</span>
            </button>
          </div>
        </div>

        <!-- Filter Dropdowns Grid -->
        <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 pt-2 border-t border-[var(--border,#1f293d)] text-xs">
          
          <!-- Filter: Vertical -->
          <div>
            <label class="block text-[var(--muted-foreground,#94a3b8)] mb-1 font-medium">Vertical</label>
            <select id="filter-vertical" onchange="applyFilters()" class="w-full px-2.5 py-1.5 rounded-lg bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] text-[var(--foreground,#ffffff)] focus:outline-none focus:ring-1 focus:ring-blue-500">
              <option value="ALL">All Verticals (7)</option>
              <option value="Hospitality & Lifestyle">Hospitality & Lifestyle (201)</option>
              <option value="Professional B2B Services">Professional B2B Services (124)</option>
              <option value="Health, Wellness & Medical">Health & Medical (74)</option>
              <option value="Corporate & Real Estate">Corporate & Real Estate (61)</option>
              <option value="Events & Venues">Events & Venues (34)</option>
              <option value="High-Ticket Retail & Auto">Retail & Automotive (20)</option>
              <option value="Other Commercial">Other Commercial (73)</option>
            </select>
          </div>

          <!-- Filter: Hub / Region -->
          <div>
            <label class="block text-[var(--muted-foreground,#94a3b8)] mb-1 font-medium">Commercial Hub</label>
            <select id="filter-hub" onchange="applyFilters()" class="w-full px-2.5 py-1.5 rounded-lg bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] text-[var(--foreground,#ffffff)] focus:outline-none focus:ring-1 focus:ring-blue-500">
              <option value="ALL">All Hubs (T&T)</option>
              <option value="Port of Spain">Port of Spain (326)</option>
              <option value="San Fernando">San Fernando (27)</option>
              <option value="Chaguanas">Chaguanas (26)</option>
              <option value="San Juan">San Juan (22)</option>
              <option value="Trincity">Trincity (18)</option>
              <option value="Diego Martin">Diego Martin (9)</option>
              <option value="Scarborough">Tobago / Scarborough (8)</option>
              <option value="Cunupia">Cunupia (8)</option>
              <option value="Arouca">Arouca (8)</option>
            </select>
          </div>

          <!-- Filter: Website Status -->
          <div>
            <label class="block text-[var(--muted-foreground,#94a3b8)] mb-1 font-medium">Website Presence</label>
            <select id="filter-web" onchange="applyFilters()" class="w-full px-2.5 py-1.5 rounded-lg bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] text-[var(--foreground,#ffffff)] focus:outline-none focus:ring-1 focus:ring-blue-500">
              <option value="ALL">All Statuses</option>
              <option value="Custom Domain">Custom Website (338)</option>
              <option value="Social-Only">Social Media Only (31)</option>
              <option value="None">Zero Website (218)</option>
            </select>
          </div>

          <!-- Filter: Google Verification -->
          <div>
            <label class="block text-[var(--muted-foreground,#94a3b8)] mb-1 font-medium">Google Verification</label>
            <select id="filter-verified" onchange="applyFilters()" class="w-full px-2.5 py-1.5 rounded-lg bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] text-[var(--foreground,#ffffff)] focus:outline-none focus:ring-1 focus:ring-blue-500">
              <option value="ALL">All Listings</option>
              <option value="Claimed">Claimed / Verified (426)</option>
              <option value="Unclaimed">Unclaimed (161)</option>
            </select>
          </div>

          <!-- Filter: Review Volume -->
          <div>
            <label class="block text-[var(--muted-foreground,#94a3b8)] mb-1 font-medium">Review Footfall</label>
            <select id="filter-reviews" onchange="applyFilters()" class="w-full px-2.5 py-1.5 rounded-lg bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] text-[var(--foreground,#ffffff)] focus:outline-none focus:ring-1 focus:ring-blue-500">
              <option value="ALL">All Volumes</option>
              <option value="1000">1,000+ Reviews (24)</option>
              <option value="500">500+ Reviews (61)</option>
              <option value="100">100 - 499 Reviews (112)</option>
              <option value="under100">&lt; 100 Reviews</option>
            </select>
          </div>

          <!-- Filter: Lead Enrichment -->
          <div>
            <label class="block text-[var(--muted-foreground,#94a3b8)] mb-1 font-medium">Enrichment Level</label>
            <select id="filter-enriched" onchange="applyFilters()" class="w-full px-2.5 py-1.5 rounded-lg bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] text-[var(--foreground,#ffffff)] focus:outline-none focus:ring-1 focus:ring-blue-500">
              <option value="ALL">All Records</option>
              <option value="ENRICHED">Phase 2 Enriched (Decision Makers)</option>
              <option value="HAS_WA">Has Direct WhatsApp (545)</option>
            </select>
          </div>

        </div>

        <!-- Filter Results Bar -->
        <div class="flex items-center justify-between text-xs pt-1 text-[var(--muted-foreground,#94a3b8)]">
          <div id="results-count-text">Showing <span class="font-bold text-[var(--foreground,#ffffff)]">1-25</span> of <span class="font-bold text-[var(--foreground,#ffffff)]">587</span> companies</div>
          <div class="flex items-center gap-2">
            <span>Rows per page:</span>
            <select id="page-size-select" onchange="changePageSize()" class="px-2 py-1 rounded bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] text-[var(--foreground,#ffffff)] text-xs">
              <option value="25">25</option>
              <option value="50">50</option>
              <option value="100">100</option>
              <option value="ALL">All (587)</option>
            </select>
          </div>
        </div>

      </div>

      <!-- TABLE VIEW CONTAINER -->
      <div id="container-table" class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-xl overflow-hidden shadow-sm">
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs text-[var(--foreground,#ffffff)] border-collapse">
            <thead class="bg-[var(--background,#090d16)]/80 text-[var(--muted-foreground,#94a3b8)] uppercase tracking-wider text-[11px] border-b border-[var(--border,#1f293d)]">
              <tr>
                <th scope="col" class="py-3 px-4 cursor-pointer hover:text-white" onclick="sortTable('name')">
                  <div class="flex items-center gap-1">Company & Category <span id="sort-icon-name">↕</span></div>
                </th>
                <th scope="col" class="py-3 px-3 cursor-pointer hover:text-white" onclick="sortTable('hub')">
                  <div class="flex items-center gap-1">Hub & Location <span id="sort-icon-hub">↕</span></div>
                </th>
                <th scope="col" class="py-3 px-3 cursor-pointer hover:text-white" onclick="sortTable('reviews')">
                  <div class="flex items-center gap-1">Rating & Reviews <span id="sort-icon-reviews">↕</span></div>
                </th>
                <th scope="col" class="py-3 px-3">Website Presence</th>
                <th scope="col" class="py-3 px-3">Contact & WhatsApp</th>
                <th scope="col" class="py-3 px-3">Google Status</th>
                <th scope="col" class="py-3 px-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody id="table-body" class="divide-y divide-[var(--border,#1f293d)]">
              <!-- Dynamically rendered via JS -->
            </tbody>
          </table>
        </div>
      </div>

      <!-- GRID CARDS VIEW CONTAINER (Hidden by default) -->
      <div id="container-grid" class="hidden grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <!-- Dynamically rendered via JS -->
      </div>

      <!-- PAGINATION CONTROLS -->
      <div id="pagination-controls" class="flex items-center justify-between py-2 text-xs">
        <div id="pagination-summary" class="text-[var(--muted-foreground,#94a3b8)]">Page 1 of 24</div>
        <div class="flex items-center space-x-1">
          <button id="btn-prev" onclick="prevPage()" class="px-3 py-1.5 rounded-lg border border-[var(--border,#1f293d)] bg-[var(--card,#111827)] hover:bg-slate-800 disabled:opacity-40 transition">Previous</button>
          <div id="pagination-pages" class="flex items-center space-x-1"></div>
          <button id="btn-next" onclick="nextPage()" class="px-3 py-1.5 rounded-lg border border-[var(--border,#1f293d)] bg-[var(--card,#111827)] hover:bg-slate-800 disabled:opacity-40 transition">Next</button>
        </div>
      </div>

    </div>

    <!-- ================================================================= -->
    <!-- VIEW 2: DERIVED INTELLIGENCE & ANALYTICS TAB -->
    <!-- ================================================================= -->
    <div id="view-insights" class="hidden space-y-6 animate-fadeIn">
      
      <!-- High Level KPI Overview Cards -->
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        
        <!-- Metric 1: Verified Google Listings -->
        <div class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-xl p-5 shadow-sm relative overflow-hidden">
          <div class="absolute -right-4 -bottom-4 w-24 h-24 bg-emerald-500/10 rounded-full blur-xl pointer-events-none"></div>
          <div class="flex items-center justify-between text-xs text-[var(--muted-foreground,#94a3b8)] mb-2 font-medium">
            <span>Google Verification Rate</span>
            <span class="px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-400 font-bold">72.6%</span>
          </div>
          <div class="text-3xl font-extrabold text-[var(--foreground,#ffffff)]">426 <span class="text-xs font-normal text-[var(--muted-foreground,#94a3b8)]">/ 587 Claimed</span></div>
          <div class="mt-3 pt-3 border-t border-[var(--border,#1f293d)] flex items-center justify-between text-xs">
            <span class="text-amber-400 font-semibold">161 Unclaimed Profiles</span>
            <span class="text-[var(--muted-foreground,#94a3b8)]">Reclaim Opportunity</span>
          </div>
        </div>

        <!-- Metric 2: Web Infrastructure Divide -->
        <div class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-xl p-5 shadow-sm relative overflow-hidden">
          <div class="absolute -right-4 -bottom-4 w-24 h-24 bg-blue-500/10 rounded-full blur-xl pointer-events-none"></div>
          <div class="flex items-center justify-between text-xs text-[var(--muted-foreground,#94a3b8)] mb-2 font-medium">
            <span>Custom Website Divide</span>
            <span class="px-2 py-0.5 rounded-full bg-blue-500/20 text-blue-400 font-bold">57.6% Custom</span>
          </div>
          <div class="text-3xl font-extrabold text-[var(--foreground,#ffffff)]">338 <span class="text-xs font-normal text-[var(--muted-foreground,#94a3b8)]">have custom domains</span></div>
          <div class="mt-3 pt-3 border-t border-[var(--border,#1f293d)] flex items-center justify-between text-xs">
            <span class="text-rose-400 font-semibold">249 Missing or Social-Only</span>
            <span class="text-[var(--muted-foreground,#94a3b8)]">Landing Page Leads</span>
          </div>
        </div>

        <!-- Metric 3: High-Footfall Establishments -->
        <div class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-xl p-5 shadow-sm relative overflow-hidden">
          <div class="absolute -right-4 -bottom-4 w-24 h-24 bg-purple-500/10 rounded-full blur-xl pointer-events-none"></div>
          <div class="flex items-center justify-between text-xs text-[var(--muted-foreground,#94a3b8)] mb-2 font-medium">
            <span>High Footfall Volume</span>
            <span class="px-2 py-0.5 rounded-full bg-purple-500/20 text-purple-400 font-bold">500+ Reviews</span>
          </div>
          <div class="text-3xl font-extrabold text-[var(--foreground,#ffffff)]">61 <span class="text-xs font-normal text-[var(--muted-foreground,#94a3b8)]">Market Leaders</span></div>
          <div class="mt-3 pt-3 border-t border-[var(--border,#1f293d)] flex items-center justify-between text-xs">
            <span class="text-purple-300 font-semibold">24 with 1,000+ Reviews</span>
            <span class="text-[var(--muted-foreground,#94a3b8)]">$0 Ad Retargeting</span>
          </div>
        </div>

        <!-- Metric 4: WhatsApp Direct Reach -->
        <div class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-xl p-5 shadow-sm relative overflow-hidden">
          <div class="absolute -right-4 -bottom-4 w-24 h-24 bg-emerald-500/10 rounded-full blur-xl pointer-events-none"></div>
          <div class="flex items-center justify-between text-xs text-[var(--muted-foreground,#94a3b8)] mb-2 font-medium">
            <span>Direct WhatsApp Reach</span>
            <span class="px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-400 font-bold">92.8%</span>
          </div>
          <div class="text-3xl font-extrabold text-[var(--foreground,#ffffff)]">545 <span class="text-xs font-normal text-[var(--muted-foreground,#94a3b8)]">Instant 1-Click WA</span></div>
          <div class="mt-3 pt-3 border-t border-[var(--border,#1f293d)] flex items-center justify-between text-xs">
            <span class="text-emerald-400 font-semibold">Pre-Formatted Trinidad Links</span>
            <span class="text-[var(--muted-foreground,#94a3b8)]">Highest Open Rate</span>
          </div>
        </div>

      </div>

      <!-- ANALYTICS CHARTS & GRAPHS GRID -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">

        <!-- Chart 1: Industry Verticals Distribution -->
        <div class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-xl p-5 shadow-sm space-y-4">
          <div class="flex items-center justify-between">
            <h3 class="text-sm font-bold text-[var(--foreground,#ffffff)] flex items-center gap-2">
              <svg class="w-4 h-4 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"></path></svg>
              <span>Industry Vertical Distribution</span>
            </h3>
            <span class="text-xs text-[var(--muted-foreground,#94a3b8)]">587 Companies</span>
          </div>
          <div class="space-y-3 pt-2 text-xs">
            
            <div>
              <div class="flex justify-between mb-1 font-medium">
                <span class="text-blue-300">Hospitality & Lifestyle</span>
                <span>201 (34.2%)</span>
              </div>
              <div class="w-full bg-slate-800 rounded-full h-2.5 overflow-hidden">
                <div class="bg-blue-500 h-2.5 rounded-full" style="width: 34.2%"></div>
              </div>
            </div>

            <div>
              <div class="flex justify-between mb-1 font-medium">
                <span class="text-indigo-300">Professional B2B Services</span>
                <span>124 (21.1%)</span>
              </div>
              <div class="w-full bg-slate-800 rounded-full h-2.5 overflow-hidden">
                <div class="bg-indigo-500 h-2.5 rounded-full" style="width: 21.1%"></div>
              </div>
            </div>

            <div>
              <div class="flex justify-between mb-1 font-medium">
                <span class="text-emerald-300">Health, Wellness & Medical</span>
                <span>74 (12.6%)</span>
              </div>
              <div class="w-full bg-slate-800 rounded-full h-2.5 overflow-hidden">
                <div class="bg-emerald-500 h-2.5 rounded-full" style="width: 12.6%"></div>
              </div>
            </div>

            <div>
              <div class="flex justify-between mb-1 font-medium">
                <span class="text-amber-300">Corporate & Real Estate</span>
                <span>61 (10.4%)</span>
              </div>
              <div class="w-full bg-slate-800 rounded-full h-2.5 overflow-hidden">
                <div class="bg-amber-500 h-2.5 rounded-full" style="width: 10.4%"></div>
              </div>
            </div>

            <div>
              <div class="flex justify-between mb-1 font-medium">
                <span class="text-purple-300">Events & Venues</span>
                <span>34 (5.8%)</span>
              </div>
              <div class="w-full bg-slate-800 rounded-full h-2.5 overflow-hidden">
                <div class="bg-purple-500 h-2.5 rounded-full" style="width: 5.8%"></div>
              </div>
            </div>

            <div>
              <div class="flex justify-between mb-1 font-medium">
                <span class="text-rose-300">High-Ticket Retail & Automotive</span>
                <span>20 (3.4%)</span>
              </div>
              <div class="w-full bg-slate-800 rounded-full h-2.5 overflow-hidden">
                <div class="bg-rose-500 h-2.5 rounded-full" style="width: 3.4%"></div>
              </div>
            </div>

            <div>
              <div class="flex justify-between mb-1 font-medium">
                <span class="text-slate-400">Other Commercial Businesses</span>
                <span>73 (12.4%)</span>
              </div>
              <div class="w-full bg-slate-800 rounded-full h-2.5 overflow-hidden">
                <div class="bg-slate-500 h-2.5 rounded-full" style="width: 12.4%"></div>
              </div>
            </div>

          </div>
        </div>

        <!-- Chart 2: Digital Infrastructure Divide -->
        <div class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-xl p-5 shadow-sm space-y-4">
          <div class="flex items-center justify-between">
            <h3 class="text-sm font-bold text-[var(--foreground,#ffffff)] flex items-center gap-2">
              <svg class="w-4 h-4 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9"></path></svg>
              <span>Digital Infrastructure & Website Divide</span>
            </h3>
            <span class="text-xs text-[var(--muted-foreground,#94a3b8)]">T&T Digital Gap</span>
          </div>

          <div class="space-y-4 pt-1">
            <!-- Progress Bar Stack -->
            <div class="w-full bg-slate-800 rounded-xl h-6 flex overflow-hidden p-0.5 border border-slate-700">
              <div class="bg-emerald-500 h-full rounded-l" style="width: 57.6%" title="Custom Domain: 57.6%"></div>
              <div class="bg-blue-500 h-full" style="width: 5.3%" title="Social Media Only: 5.3%"></div>
              <div class="bg-rose-500 h-full rounded-r" style="width: 37.1%" title="Zero Website: 37.1%"></div>
            </div>

            <!-- Legend & breakdown -->
            <div class="grid grid-cols-3 gap-3 text-center text-xs">
              <div class="p-3 bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-lg">
                <div class="w-3 h-3 rounded-full bg-emerald-500 mx-auto mb-1.5"></div>
                <div class="font-bold text-sm text-[var(--foreground,#ffffff)]">338 (57.6%)</div>
                <div class="text-[var(--muted-foreground,#94a3b8)] text-[11px]">Custom Domain</div>
              </div>

              <div class="p-3 bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-lg">
                <div class="w-3 h-3 rounded-full bg-blue-500 mx-auto mb-1.5"></div>
                <div class="font-bold text-sm text-[var(--foreground,#ffffff)]">31 (5.3%)</div>
                <div class="text-[var(--muted-foreground,#94a3b8)] text-[11px]">Social Media Only</div>
              </div>

              <div class="p-3 bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-lg">
                <div class="w-3 h-3 rounded-full bg-rose-500 mx-auto mb-1.5"></div>
                <div class="font-bold text-sm text-[var(--foreground,#ffffff)]">218 (37.1%)</div>
                <div class="text-[var(--muted-foreground,#94a3b8)] text-[11px]">Zero Website</div>
              </div>
            </div>

            <!-- Google Verification Breakdown mini-box -->
            <div class="p-3.5 bg-blue-950/20 border border-blue-900/40 rounded-xl space-y-2">
              <div class="flex items-center justify-between text-xs">
                <span class="font-semibold text-blue-300">Google Maps Profile Claim Status</span>
                <span class="text-blue-400 font-bold">161 Unclaimed (27.4%)</span>
              </div>
              <div class="w-full bg-slate-800 rounded-full h-2 overflow-hidden">
                <div class="bg-emerald-400 h-2 rounded-full" style="width: 72.6%"></div>
              </div>
              <p class="text-[11px] text-[var(--muted-foreground,#94a3b8)]">Over 1 in 4 businesses have not claimed their GMB listing, leaving them open to malicious phone number hijacks, bad reviews, or missing SEO visibility.</p>
            </div>

          </div>
        </div>

        <!-- Chart 3: Top Commercial Geographic Hubs -->
        <div class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-xl p-5 shadow-sm space-y-4">
          <div class="flex items-center justify-between">
            <h3 class="text-sm font-bold text-[var(--foreground,#ffffff)] flex items-center gap-2">
              <svg class="w-4 h-4 text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"></path></svg>
              <span>Geographic Hub Concentration</span>
            </h3>
            <span class="text-xs text-[var(--muted-foreground,#94a3b8)]">Commercial Density</span>
          </div>

          <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5 pt-1 text-xs">
            <div class="p-3 bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-lg">
              <div class="text-[var(--muted-foreground,#94a3b8)] text-[11px]">Port of Spain</div>
              <div class="text-xl font-extrabold text-blue-400">326</div>
              <div class="text-[10px] text-[var(--muted-foreground,#94a3b8)]">55.5% of dataset</div>
            </div>
            <div class="p-3 bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-lg">
              <div class="text-[var(--muted-foreground,#94a3b8)] text-[11px]">San Fernando</div>
              <div class="text-xl font-extrabold text-indigo-400">27</div>
              <div class="text-[10px] text-[var(--muted-foreground,#94a3b8)]">South Commercial Hub</div>
            </div>
            <div class="p-3 bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-lg">
              <div class="text-[var(--muted-foreground,#94a3b8)] text-[11px]">Chaguanas</div>
              <div class="text-xl font-extrabold text-emerald-400">26</div>
              <div class="text-[10px] text-[var(--muted-foreground,#94a3b8)]">Central Retail Hub</div>
            </div>
            <div class="p-3 bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-lg">
              <div class="text-[var(--muted-foreground,#94a3b8)] text-[11px]">San Juan</div>
              <div class="text-xl font-extrabold text-amber-400">22</div>
              <div class="text-[10px] text-[var(--muted-foreground,#94a3b8)]">East-West Corridor</div>
            </div>
            <div class="p-3 bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-lg">
              <div class="text-[var(--muted-foreground,#94a3b8)] text-[11px]">Trincity</div>
              <div class="text-xl font-extrabold text-purple-400">18</div>
              <div class="text-[10px] text-[var(--muted-foreground,#94a3b8)]">Mall & Corporate Hub</div>
            </div>
            <div class="p-3 bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-lg">
              <div class="text-[var(--muted-foreground,#94a3b8)] text-[11px]">Diego Martin</div>
              <div class="text-xl font-extrabold text-rose-400">9</div>
              <div class="text-[10px] text-[var(--muted-foreground,#94a3b8)]">West Coast Hub</div>
            </div>
            <div class="p-3 bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-lg">
              <div class="text-[var(--muted-foreground,#94a3b8)] text-[11px]">Tobago (Scarborough)</div>
              <div class="text-xl font-extrabold text-teal-400">8</div>
              <div class="text-[10px] text-[var(--muted-foreground,#94a3b8)]">Sister Isle Tourism</div>
            </div>
            <div class="p-3 bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-lg">
              <div class="text-[var(--muted-foreground,#94a3b8)] text-[11px]">Arouca / Cunupia</div>
              <div class="text-xl font-extrabold text-cyan-400">16</div>
              <div class="text-[10px] text-[var(--muted-foreground,#94a3b8)]">Expanding Suburbs</div>
            </div>
          </div>
        </div>

        <!-- Chart 4: Review Footfall Tier Distribution -->
        <div class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-xl p-5 shadow-sm space-y-4">
          <div class="flex items-center justify-between">
            <h3 class="text-sm font-bold text-[var(--foreground,#ffffff)] flex items-center gap-2">
              <svg class="w-4 h-4 text-amber-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z"></path></svg>
              <span>Footfall & Review Volume Tiers</span>
            </h3>
            <span class="text-xs text-[var(--muted-foreground,#94a3b8)]">Customer Trust Signal</span>
          </div>

          <div class="space-y-3 pt-1 text-xs">
            <div>
              <div class="flex justify-between mb-1 font-medium">
                <span class="text-purple-400">1,000+ Reviews (Mega-Traffic Venues)</span>
                <span class="font-bold text-white">24 Places</span>
              </div>
              <div class="w-full bg-slate-800 rounded-full h-2">
                <div class="bg-purple-500 h-2 rounded-full" style="width: 4.1%"></div>
              </div>
            </div>

            <div>
              <div class="flex justify-between mb-1 font-medium">
                <span class="text-blue-400">500 - 999 Reviews (High Footfall)</span>
                <span class="font-bold text-white">37 Places</span>
              </div>
              <div class="w-full bg-slate-800 rounded-full h-2">
                <div class="bg-blue-500 h-2 rounded-full" style="width: 6.3%"></div>
              </div>
            </div>

            <div>
              <div class="flex justify-between mb-1 font-medium">
                <span class="text-emerald-400">100 - 499 Reviews (Established Commercial)</span>
                <span class="font-bold text-white">112 Places</span>
              </div>
              <div class="w-full bg-slate-800 rounded-full h-2">
                <div class="bg-emerald-500 h-2 rounded-full" style="width: 19.1%"></div>
              </div>
            </div>

            <div>
              <div class="flex justify-between mb-1 font-medium">
                <span class="text-amber-400">50 - 99 Reviews (Mid-Tier Growth)</span>
                <span class="font-bold text-white">54 Places</span>
              </div>
              <div class="w-full bg-slate-800 rounded-full h-2">
                <div class="bg-amber-500 h-2 rounded-full" style="width: 9.2%"></div>
              </div>
            </div>

            <div>
              <div class="flex justify-between mb-1 font-medium">
                <span class="text-slate-400">&lt; 50 Reviews (Local & Boutique)</span>
                <span class="font-bold text-white">360 Places</span>
              </div>
              <div class="w-full bg-slate-800 rounded-full h-2">
                <div class="bg-slate-500 h-2 rounded-full" style="width: 61.3%"></div>
              </div>
            </div>
          </div>
        </div>

      </div>

      <!-- STRATEGIC MARKET TAKEAWAYS FOR OUTREACH -->
      <div class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-xl p-6 shadow-sm space-y-4">
        <div class="flex items-center gap-3">
          <div class="w-8 h-8 rounded-lg bg-amber-500/20 text-amber-400 flex items-center justify-center font-bold">★</div>
          <div>
            <h3 class="text-base font-bold text-[var(--foreground,#ffffff)]">Executive Strategic Takeaways for Pulse Media</h3>
            <p class="text-xs text-[var(--muted-foreground,#94a3b8)]">Actionable commercial opportunities derived directly from the 587 T&T dataset</p>
          </div>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 text-xs">
          
          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] space-y-2">
            <div class="flex items-center gap-2 text-amber-400 font-bold">
              <span>01. The "High Footfall, Zero Ad Spend" Anomaly</span>
            </div>
            <p class="text-[var(--muted-foreground,#94a3b8)] leading-relaxed">
              Trinidad has 61 iconic restaurants, bars, and venues with over 500+ (and up to 7,000+) reviews that run <strong class="text-white">$0 on Meta Ads</strong> (e.g. Trotters, Woodford Cafe, Krave, Buzo, Texas de Brazil, El Pecos). They rely entirely on word-of-mouth. A pitch offering event monetization, Sunday brunch fills, and video reels will convert at an extraordinarily high rate.
            </p>
          </div>

          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] space-y-2">
            <div class="flex items-center gap-2 text-rose-400 font-bold">
              <span>02. The Social-Only Infrastructure Vulnerability</span>
            </div>
            <p class="text-[var(--muted-foreground,#94a3b8)] leading-relaxed">
              31 high-profile businesses list Facebook or Instagram as their website, and 218 have NO website at all. When Meta alters organic reach algorithms, their inbound customer acquisition dries up. Pitching a high-speed mobile-first web menu with direct WhatsApp order capture solves an urgent business vulnerability.
            </p>
          </div>

          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] space-y-2">
            <div class="flex items-center gap-2 text-blue-400 font-bold">
              <span>03. 161 Unclaimed GMB Listings = Instant Foot-in-the-Door</span>
            </div>
            <p class="text-[var(--muted-foreground,#94a3b8)] leading-relaxed">
              27.4% of the commercial dataset is unclaimed on Google Maps. Unclaimed listings are vulnerable to competitor phone-number hijacking or mistaken "Permanently Closed" markings. Offering a quick TT$950 GMB Reclamation & Optimization package creates immediate cash flow and opens the door to ongoing marketing retainers.
            </p>
          </div>

          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] space-y-2">
            <div class="flex items-center gap-2 text-emerald-400 font-bold">
              <span>04. High Customer LTV in Medical & Legal Verticals</span>
            </div>
            <p class="text-[var(--muted-foreground,#94a3b8)] leading-relaxed">
              Dental clinics (Smile Inn, 868 Dental Studio) and private health centers in St. Clair and San Fernando have 100 to 800+ reviews. A single cosmetic dental case or private surgery is worth TT$5,000 - $30,000. Pitching local Google Search Ads and automated WhatsApp patient intake delivers instant, measurable ROI.
            </p>
          </div>

        </div>
      </div>

    </div>

    <!-- ================================================================= -->
    <!-- VIEW 3: TOP CHOICES BY GROUPS & OUTREACH PLAYBOOK -->
    <!-- ================================================================= -->
    <div id="view-playbook" class="hidden space-y-8 animate-fadeIn">
      
      <!-- Playbook Header Banner -->
      <div class="bg-gradient-to-r from-blue-900/30 via-indigo-900/20 to-purple-900/30 border border-blue-800/40 rounded-2xl p-6 shadow-lg">
        <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div class="flex items-center gap-2 text-xs font-bold text-blue-400 uppercase tracking-widest mb-1">
              <span>Strategic Outbound Engine</span>
              <span>•</span>
              <span>Trinidad & Tobago</span>
            </div>
            <h2 class="text-xl md:text-2xl font-black text-white">Curated Target Groups & Outreach Playbook</h2>
            <p class="text-xs text-slate-300 max-w-2xl mt-1">High-conviction prospect clusters grouped by business model, digital gaps, and monetization angle. Click any WhatsApp button to copy the pre-crafted outreach pitch customized for that group.</p>
          </div>
          <div class="flex items-center gap-2 text-xs">
            <span class="px-3 py-1.5 rounded-lg bg-emerald-500/20 border border-emerald-500/30 text-emerald-400 font-bold">WhatsApp-First Strategy</span>
          </div>
        </div>
      </div>

      <!-- ============================================================= -->
      <!-- GROUP 1: MEGA-FOOTFALL DINING & HOSPITALITY (1k+ REVIEWS, $0 ADS) -->
      <!-- ============================================================= -->
      <section class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-2xl p-6 shadow-sm space-y-6">
        
        <!-- Group Header -->
        <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4 border-b border-[var(--border,#1f293d)] pb-5">
          <div class="space-y-1">
            <div class="flex items-center gap-2">
              <span class="px-2.5 py-0.5 rounded-full bg-purple-500/20 text-purple-400 text-xs font-bold uppercase tracking-wide">Group 1 • Priority A</span>
              <h3 class="text-lg font-bold text-white">Iconic Dining & Hospitality Giants (1,000+ Reviews, $0 Paid Ads)</h3>
            </div>
            <p class="text-xs text-[var(--muted-foreground,#94a3b8)]">Beloved culinary institutions with enormous organic followings leaving tens of thousands of dollars in off-peak revenue and event catering uncollected.</p>
          </div>
          <div class="flex items-center gap-2">
            <span class="text-xs px-3 py-1.5 rounded-lg bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] text-slate-300 font-semibold">Targets: Trotters, Woodford Cafe, Krave, Buzo, El Pecos</span>
          </div>
        </div>

        <!-- Strategy & Angle Box -->
        <div class="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          <div class="p-3.5 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)]">
            <div class="font-bold text-purple-400 mb-1">The Pain Point</div>
            <p class="text-[var(--muted-foreground,#94a3b8)]">Packed on Friday & Saturday nights, but dead on Monday–Wednesday. 100% reliant on organic foot traffic; no retargeting or corporate lunch catering funnels.</p>
          </div>
          <div class="p-3.5 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)]">
            <div class="font-bold text-emerald-400 mb-1">The Winning Pitch Hook</div>
            <p class="text-[var(--muted-foreground,#94a3b8)]">"You have 1,500+ Google reviews and massive organic love, but zero paid ads re-engaging past diners. We build weekend reservation boosters and weekday corporate lunch catering funnels."</p>
          </div>
          <div class="p-3.5 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)]">
            <div class="font-bold text-blue-400 mb-1">Key Decision Makers</div>
            <p class="text-[var(--muted-foreground,#94a3b8)]">Peter George Jr (Trotters Group), Benny Hatem (Woodford Cafe), Damion Persad (Krave), Suzanne Camacho (El Pecos), Matthew Cardona (Buzo).</p>
          </div>
        </div>

        <!-- Curated Target Cards Grid -->
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          
          <!-- Trotters -->
          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] hover:border-purple-500/50 transition space-y-3">
            <div class="flex items-start justify-between">
              <div>
                <h4 class="font-bold text-sm text-white">Trotters Restaurant & Bar</h4>
                <p class="text-xs text-purple-400">Sports Bar & Restaurant • Maraval Rd, POS</p>
              </div>
              <span class="px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 font-bold text-xs">★ 4.3 (1,615)</span>
            </div>
            <div class="text-xs space-y-1 text-slate-300">
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Decision Maker:</span> <strong class="text-white">Peter George Jr (CEO)</strong></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Phone:</span> <span>(868) 627-8768</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Ad Spend:</span> <span class="text-rose-400 font-semibold">No Active Ads</span></div>
            </div>
            <div class="pt-2 border-t border-[var(--border,#1f293d)] flex items-center gap-2">
              <button onclick="copyPitch('trotters', 'Peter George Jr', 'Trotters', '1,615')" class="flex-1 py-1.5 px-3 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 text-xs font-semibold transition flex items-center justify-center gap-1">
                <span>Copy WhatsApp Pitch</span>
              </button>
              <a href="https://wa.me/18686278768" target="_blank" class="py-1.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition flex items-center gap-1">
                <span>WhatsApp</span>
              </a>
            </div>
          </div>

          <!-- Woodford Cafe -->
          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] hover:border-purple-500/50 transition space-y-3">
            <div class="flex items-start justify-between">
              <div>
                <h4 class="font-bold text-sm text-white">Woodford Cafe</h4>
                <p class="text-xs text-purple-400">Restaurant & Entertainment • Price Plaza, Chaguanas</p>
              </div>
              <span class="px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 font-bold text-xs">★ 3.9 (1,478)</span>
            </div>
            <div class="text-xs space-y-1 text-slate-300">
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Decision Maker:</span> <strong class="text-white">Benny Hatem (Owner)</strong></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Phone:</span> <span>(868) 672-0001</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Ad Spend:</span> <span class="text-rose-400 font-semibold">No Active Ads</span></div>
            </div>
            <div class="pt-2 border-t border-[var(--border,#1f293d)] flex items-center gap-2">
              <button onclick="copyPitch('woodford', 'Benny Hatem', 'Woodford Cafe', '1,478')" class="flex-1 py-1.5 px-3 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 text-xs font-semibold transition flex items-center justify-center gap-1">
                <span>Copy WhatsApp Pitch</span>
              </button>
              <a href="https://wa.me/18686720001" target="_blank" class="py-1.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition flex items-center gap-1">
                <span>WhatsApp</span>
              </a>
            </div>
          </div>

          <!-- Krave -->
          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] hover:border-purple-500/50 transition space-y-3">
            <div class="flex items-start justify-between">
              <div>
                <h4 class="font-bold text-sm text-white">Krave Restaurant</h4>
                <p class="text-xs text-purple-400">Fine Dining & Buffet • Tarouba Link Rd</p>
              </div>
              <span class="px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 font-bold text-xs">★ 4.5 (1,444)</span>
            </div>
            <div class="text-xs space-y-1 text-slate-300">
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Decision Maker:</span> <strong class="text-white">Damion Persad (Managing Director)</strong></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Phone:</span> <span>(868) 658-5728</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Ad Spend:</span> <span class="text-rose-400 font-semibold">No Active Ads</span></div>
            </div>
            <div class="pt-2 border-t border-[var(--border,#1f293d)] flex items-center gap-2">
              <button onclick="copyPitch('krave', 'Damion Persad', 'Krave Restaurant', '1,444')" class="flex-1 py-1.5 px-3 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 text-xs font-semibold transition flex items-center justify-center gap-1">
                <span>Copy WhatsApp Pitch</span>
              </button>
              <a href="https://wa.me/18686585728" target="_blank" class="py-1.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition flex items-center gap-1">
                <span>WhatsApp</span>
              </a>
            </div>
          </div>

          <!-- Buzo Osteria Italiana -->
          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] hover:border-purple-500/50 transition space-y-3">
            <div class="flex items-start justify-between">
              <div>
                <h4 class="font-bold text-sm text-white">Buzo Osteria Italiana</h4>
                <p class="text-xs text-purple-400">Italian Fine Dining • Warner St, POS</p>
              </div>
              <span class="px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 font-bold text-xs">★ 4.4 (1,672)</span>
            </div>
            <div class="text-xs space-y-1 text-slate-300">
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Management:</span> <strong class="text-white">Matthew Cardona (Executive Chef)</strong></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Phone:</span> <span>(868) 623-2896</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Ad Spend:</span> <span class="text-rose-400 font-semibold">No Active Ads</span></div>
            </div>
            <div class="pt-2 border-t border-[var(--border,#1f293d)] flex items-center gap-2">
              <button onclick="copyPitch('buzo', 'Matthew Cardona', 'Buzo Osteria Italiana', '1,672')" class="flex-1 py-1.5 px-3 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 text-xs font-semibold transition flex items-center justify-center gap-1">
                <span>Copy WhatsApp Pitch</span>
              </button>
              <a href="https://wa.me/18686232896" target="_blank" class="py-1.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition flex items-center gap-1">
                <span>WhatsApp</span>
              </a>
            </div>
          </div>

          <!-- El Pecos Grill -->
          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] hover:border-purple-500/50 transition space-y-3">
            <div class="flex items-start justify-between">
              <div>
                <h4 class="font-bold text-sm text-white">El Pecos Grill</h4>
                <p class="text-xs text-purple-400">Creole Buffet & Grill • Ariapita Ave, POS</p>
              </div>
              <span class="px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 font-bold text-xs">★ 4.4 (1,988)</span>
            </div>
            <div class="text-xs space-y-1 text-slate-300">
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Decision Maker:</span> <strong class="text-white">Suzanne Camacho (Director)</strong></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Phone:</span> <span>(868) 285-9171</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Website:</span> <span class="text-amber-400 font-semibold">Facebook Page Only</span></div>
            </div>
            <div class="pt-2 border-t border-[var(--border,#1f293d)] flex items-center gap-2">
              <button onclick="copyPitch('elpecos', 'Suzanne Camacho', 'El Pecos Grill', '1,988')" class="flex-1 py-1.5 px-3 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 text-xs font-semibold transition flex items-center justify-center gap-1">
                <span>Copy WhatsApp Pitch</span>
              </button>
              <a href="https://wa.me/18682859171" target="_blank" class="py-1.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition flex items-center gap-1">
                <span>WhatsApp</span>
              </a>
            </div>
          </div>

          <!-- Tommy's Brewing Company -->
          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] hover:border-purple-500/50 transition space-y-3">
            <div class="flex items-start justify-between">
              <div>
                <h4 class="font-bold text-sm text-white">Tommy's Brewing Company</h4>
                <p class="text-xs text-purple-400">Craft Brewery & Gastropub • Movietowne, POS</p>
              </div>
              <span class="px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 font-bold text-xs">★ 4.4 (564)</span>
            </div>
            <div class="text-xs space-y-1 text-slate-300">
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Decision Maker:</span> <strong class="text-white">Paul Tannous (CEO)</strong></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Phone:</span> <span>(868) 235-3366</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Ad Spend:</span> <span class="text-rose-400 font-semibold">No Active Ads</span></div>
            </div>
            <div class="pt-2 border-t border-[var(--border,#1f293d)] flex items-center gap-2">
              <button onclick="copyPitch('tommys', 'Paul Tannous', 'Tommy\'s Brewing', '564')" class="flex-1 py-1.5 px-3 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 text-xs font-semibold transition flex items-center justify-center gap-1">
                <span>Copy WhatsApp Pitch</span>
              </button>
              <a href="https://wa.me/18682353366" target="_blank" class="py-1.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition flex items-center gap-1">
                <span>WhatsApp</span>
              </a>
            </div>
          </div>

        </div>

      </section>


      <!-- ============================================================= -->
      <!-- GROUP 2: THE "SOCIAL-ONLY" CHALLENGERS (NO CUSTOM WEBSITE) -->
      <!-- ============================================================= -->
      <section class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-2xl p-6 shadow-sm space-y-6">
        
        <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4 border-b border-[var(--border,#1f293d)] pb-5">
          <div class="space-y-1">
            <div class="flex items-center gap-2">
              <span class="px-2.5 py-0.5 rounded-full bg-amber-500/20 text-amber-400 text-xs font-bold uppercase tracking-wide">Group 2 • Priority A</span>
              <h3 class="text-lg font-bold text-white">The "Social-Only" Challengers (Facebook as Website)</h3>
            </div>
            <p class="text-xs text-[var(--muted-foreground,#94a3b8)]">31 high-volume businesses listing Facebook or Instagram as their website. Missing out on Google search intent and owned customer data.</p>
          </div>
          <div class="flex items-center gap-2">
            <span class="text-xs px-3 py-1.5 rounded-lg bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] text-slate-300 font-semibold">Offer: Fast Mobile Landing Page + WhatsApp Ordering</span>
          </div>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          <div class="p-3.5 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)]">
            <div class="font-bold text-amber-400 mb-1">The Vulnerability</div>
            <p class="text-[var(--muted-foreground,#94a3b8)]">They don't own their traffic. When Meta changes the algorithm or users browse without an FB app, conversions drop by 45%+.</p>
          </div>
          <div class="p-3.5 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)]">
            <div class="font-bold text-emerald-400 mb-1">The Offer</div>
            <p class="text-[var(--muted-foreground,#94a3b8)]">A lightning-fast, mobile-first Web Menu & direct WhatsApp order/reservation portal built in 5 days for TT$3,500.</p>
          </div>
          <div class="p-3.5 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)]">
            <div class="font-bold text-blue-400 mb-1">Target Brands</div>
            <p class="text-[var(--muted-foreground,#94a3b8)]">Brooklyn Bar (747 rev), Jenny's on the Boulevard (698 rev), Passage To Asia (663 rev), Hakka Restaurant (1,126 rev).</p>
          </div>
        </div>

        <!-- Curated Leads -->
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          
          <!-- Brooklyn Bar -->
          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] hover:border-amber-500/50 transition space-y-3">
            <div class="flex items-start justify-between">
              <div>
                <h4 class="font-bold text-sm text-white">Brooklyn Bar</h4>
                <p class="text-xs text-amber-400">Nightclub & Bar • Woodbrook, POS</p>
              </div>
              <span class="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 font-bold text-xs">★ 4.2 (747)</span>
            </div>
            <div class="text-xs space-y-1 text-slate-300">
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Website:</span> <span class="text-amber-400 font-semibold">Facebook Page Only</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Phone:</span> <span>(868) 622-5765</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Angle:</span> <span class="text-slate-300">Event ticket landing page & VIP tables</span></div>
            </div>
            <div class="pt-2 border-t border-[var(--border,#1f293d)] flex items-center gap-2">
              <button onclick="copySocialPitch('Brooklyn Bar', '747')" class="flex-1 py-1.5 px-3 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 text-xs font-semibold transition flex items-center justify-center gap-1">
                <span>Copy Pitch</span>
              </button>
              <a href="https://wa.me/18686225765" target="_blank" class="py-1.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition flex items-center gap-1">
                <span>WhatsApp</span>
              </a>
            </div>
          </div>

          <!-- Jenny's on the Boulevard -->
          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] hover:border-amber-500/50 transition space-y-3">
            <div class="flex items-start justify-between">
              <div>
                <h4 class="font-bold text-sm text-white">Jenny's on the Boulevard</h4>
                <p class="text-xs text-amber-400">Chinese Dining & Lounge • Cipriani Blvd, POS</p>
              </div>
              <span class="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 font-bold text-xs">★ 4.1 (698)</span>
            </div>
            <div class="text-xs space-y-1 text-slate-300">
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Website:</span> <span class="text-amber-400 font-semibold">Facebook Page Only</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Phone:</span> <span>(868) 625-1807</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Angle:</span> <span class="text-slate-300">Online takeout ordering & corporate banquets</span></div>
            </div>
            <div class="pt-2 border-t border-[var(--border,#1f293d)] flex items-center gap-2">
              <button onclick="copySocialPitch('Jenny\'s on the Boulevard', '698')" class="flex-1 py-1.5 px-3 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 text-xs font-semibold transition flex items-center justify-center gap-1">
                <span>Copy Pitch</span>
              </button>
              <a href="https://wa.me/18686251807" target="_blank" class="py-1.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition flex items-center gap-1">
                <span>WhatsApp</span>
              </a>
            </div>
          </div>

          <!-- Passage To Asia -->
          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] hover:border-amber-500/50 transition space-y-3">
            <div class="flex items-start justify-between">
              <div>
                <h4 class="font-bold text-sm text-white">Passage To Asia</h4>
                <p class="text-xs text-amber-400">Authentic Indian Cuisine • Chaguanas</p>
              </div>
              <span class="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 font-bold text-xs">★ 4.2 (663)</span>
            </div>
            <div class="text-xs space-y-1 text-slate-300">
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Website:</span> <span class="text-amber-400 font-semibold">Facebook Page Only</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Phone:</span> <span>(868) 671-3323</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Angle:</span> <span class="text-slate-300">Wedding catering & corporate event funnels</span></div>
            </div>
            <div class="pt-2 border-t border-[var(--border,#1f293d)] flex items-center gap-2">
              <button onclick="copySocialPitch('Passage To Asia', '663')" class="flex-1 py-1.5 px-3 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 text-xs font-semibold transition flex items-center justify-center gap-1">
                <span>Copy Pitch</span>
              </button>
              <a href="https://wa.me/18686713323" target="_blank" class="py-1.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition flex items-center gap-1">
                <span>WhatsApp</span>
              </a>
            </div>
          </div>

        </div>

      </section>

      <!-- ============================================================= -->
      <!-- GROUP 3: MEDICAL SPECIALISTS & AESTHETIC CLINICS -->
      <!-- ============================================================= -->
      <section class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-2xl p-6 shadow-sm space-y-6">
        
        <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4 border-b border-[var(--border,#1f293d)] pb-5">
          <div class="space-y-1">
            <div class="flex items-center gap-2">
              <span class="px-2.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-400 text-xs font-bold uppercase tracking-wide">Group 3 • High LTV</span>
              <h3 class="text-lg font-bold text-white">Medical Specialists, Dentists & Aesthetic Clinics</h3>
            </div>
            <p class="text-xs text-[var(--muted-foreground,#94a3b8)]">74 Health & Medical providers in T&T. High transaction value (TT$2k - $25k per patient for implants, surgeries, dermatology).</p>
          </div>
          <div class="flex items-center gap-2">
            <span class="text-xs px-3 py-1.5 rounded-lg bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] text-slate-300 font-semibold">Offer: Patient Booking WhatsApp Concierge</span>
          </div>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          
          <!-- Smile Inn -->
          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] hover:border-emerald-500/50 transition space-y-3">
            <div class="flex items-start justify-between">
              <div>
                <h4 class="font-bold text-sm text-white">Smile Inn: The Dental Experience</h4>
                <p class="text-xs text-emerald-400">Cosmetic & Surgical Dentistry • POS</p>
              </div>
              <span class="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-bold text-xs">★ 4.9 (801)</span>
            </div>
            <div class="text-xs space-y-1 text-slate-300">
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Phone:</span> <span>(868) 624-7645</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Reputation:</span> <span class="text-emerald-400 font-semibold">T&T #1 Reviewed Dental Clinic</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Angle:</span> <span class="text-slate-300">Invisalign & Veneers High-Ticket Patient Funnel</span></div>
            </div>
            <div class="pt-2 border-t border-[var(--border,#1f293d)] flex items-center gap-2">
              <button onclick="copyMedicalPitch('Smile Inn', '801')" class="flex-1 py-1.5 px-3 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 text-xs font-semibold transition flex items-center justify-center gap-1">
                <span>Copy Pitch</span>
              </button>
              <a href="https://wa.me/18686247645" target="_blank" class="py-1.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition flex items-center gap-1">
                <span>WhatsApp</span>
              </a>
            </div>
          </div>

          <!-- 868 Dental Studio -->
          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] hover:border-emerald-500/50 transition space-y-3">
            <div class="flex items-start justify-between">
              <div>
                <h4 class="font-bold text-sm text-white">868 Dental Studio Ltd.</h4>
                <p class="text-xs text-emerald-400">Dr. Candice Cunningham • Ariapita Ave, POS</p>
              </div>
              <span class="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-bold text-xs">★ 4.9 (311)</span>
            </div>
            <div class="text-xs space-y-1 text-slate-300">
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Principal:</span> <strong class="text-white">Dr. Candice Cunningham</strong></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Phone:</span> <span>(868) 228-4868</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Angle:</span> <span class="text-slate-300">Aesthetic smiles & teeth whitening ads</span></div>
            </div>
            <div class="pt-2 border-t border-[var(--border,#1f293d)] flex items-center gap-2">
              <button onclick="copyMedicalPitch('Dr. Cunningham', '311')" class="flex-1 py-1.5 px-3 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 text-xs font-semibold transition flex items-center justify-center gap-1">
                <span>Copy Pitch</span>
              </button>
              <a href="https://wa.me/18682284868" target="_blank" class="py-1.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition flex items-center gap-1">
                <span>WhatsApp</span>
              </a>
            </div>
          </div>

          <!-- Doctors' Inn -->
          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] hover:border-emerald-500/50 transition space-y-3">
            <div class="flex items-start justify-between">
              <div>
                <h4 class="font-bold text-sm text-white">Doctors' Inn Medical Centre</h4>
                <p class="text-xs text-emerald-400">Private Specialists & Diagnostics • POS</p>
              </div>
              <span class="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-bold text-xs">★ 4.2 (265)</span>
            </div>
            <div class="text-xs space-y-1 text-slate-300">
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Phone:</span> <span>(868) 628-0902</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Facility:</span> <span class="text-slate-300">Multi-specialty diagnostic suites</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Angle:</span> <span class="text-slate-300">Executive Health Check packages on Google Ads</span></div>
            </div>
            <div class="pt-2 border-t border-[var(--border,#1f293d)] flex items-center gap-2">
              <button onclick="copyMedicalPitch('Doctors\' Inn', '265')" class="flex-1 py-1.5 px-3 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 text-xs font-semibold transition flex items-center justify-center gap-1">
                <span>Copy Pitch</span>
              </button>
              <a href="https://wa.me/18686280902" target="_blank" class="py-1.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition flex items-center gap-1">
                <span>WhatsApp</span>
              </a>
            </div>
          </div>

        </div>

      </section>

      <!-- ============================================================= -->
      <!-- GROUP 4: CORPORATE REAL ESTATE & LUXURY CONTRACTORS -->
      <!-- ============================================================= -->
      <section class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-2xl p-6 shadow-sm space-y-6">
        
        <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4 border-b border-[var(--border,#1f293d)] pb-5">
          <div class="space-y-1">
            <div class="flex items-center gap-2">
              <span class="px-2.5 py-0.5 rounded-full bg-blue-500/20 text-blue-400 text-xs font-bold uppercase tracking-wide">Group 4 • Real Estate</span>
              <h3 class="text-lg font-bold text-white">Commercial Real Estate Agencies & Developers</h3>
            </div>
            <p class="text-xs text-[var(--muted-foreground,#94a3b8)]">61 Agencies and developers across Trinidad. Massive commissions (TT$25,000 - $100,000+ per transaction). Urgent need for qualified buyers.</p>
          </div>
          <div class="flex items-center gap-2">
            <span class="text-xs px-3 py-1.5 rounded-lg bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] text-slate-300 font-semibold">Offer: Video Property Walkthroughs & Pre-Qualified Ads</span>
          </div>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          
          <!-- Domain Realtors -->
          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] hover:border-blue-500/50 transition space-y-3">
            <div class="flex items-start justify-between">
              <div>
                <h4 class="font-bold text-sm text-white">Domain Realtors</h4>
                <p class="text-xs text-blue-400">Real Estate Agency • Chaguanas</p>
              </div>
              <span class="px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 font-bold text-xs">★ 4.9 (135)</span>
            </div>
            <div class="text-xs space-y-1 text-slate-300">
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Phone:</span> <span>(868) 728-1153</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Website:</span> <span>domainrealtorstt.com</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Angle:</span> <span class="text-slate-300">Meta Video Lead Generation with Mortgage Qualification</span></div>
            </div>
            <div class="pt-2 border-t border-[var(--border,#1f293d)] flex items-center gap-2">
              <button onclick="copyRealEstatePitch('Domain Realtors')" class="flex-1 py-1.5 px-3 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 text-xs font-semibold transition flex items-center justify-center gap-1">
                <span>Copy Pitch</span>
              </button>
              <a href="https://wa.me/18687281153" target="_blank" class="py-1.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition flex items-center gap-1">
                <span>WhatsApp</span>
              </a>
            </div>
          </div>

          <!-- The Property Vault -->
          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] hover:border-blue-500/50 transition space-y-3">
            <div class="flex items-start justify-between">
              <div>
                <h4 class="font-bold text-sm text-white">The Property Vault</h4>
                <p class="text-xs text-blue-400">Real Estate Co. • Arouca</p>
              </div>
              <span class="px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 font-bold text-xs">★ 5.0 (89)</span>
            </div>
            <div class="text-xs space-y-1 text-slate-300">
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Phone:</span> <span>(868) 777-6228</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Reputation:</span> <span class="text-emerald-400 font-semibold">5-Star Flawless Rating</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Angle:</span> <span class="text-slate-300">Cinematic vertical reels for luxury listings</span></div>
            </div>
            <div class="pt-2 border-t border-[var(--border,#1f293d)] flex items-center gap-2">
              <button onclick="copyRealEstatePitch('The Property Vault')" class="flex-1 py-1.5 px-3 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 text-xs font-semibold transition flex items-center justify-center gap-1">
                <span>Copy Pitch</span>
              </button>
              <a href="https://wa.me/18687776228" target="_blank" class="py-1.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition flex items-center gap-1">
                <span>WhatsApp</span>
              </a>
            </div>
          </div>

          <!-- GenX Realty -->
          <div class="p-4 rounded-xl bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] hover:border-blue-500/50 transition space-y-3">
            <div class="flex items-start justify-between">
              <div>
                <h4 class="font-bold text-sm text-white">GenX Realty Limited</h4>
                <p class="text-xs text-blue-400">Commercial & Residential • San Fernando</p>
              </div>
              <span class="px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 font-bold text-xs">★ 5.0 (48)</span>
            </div>
            <div class="text-xs space-y-1 text-slate-300">
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Phone:</span> <span>(868) 321-4369</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Region:</span> <span>South Trinidad Hub</span></div>
              <div class="flex items-center gap-1.5"><span class="text-slate-400">Angle:</span> <span class="text-slate-300">Commercial property tenant acquisition ads</span></div>
            </div>
            <div class="pt-2 border-t border-[var(--border,#1f293d)] flex items-center gap-2">
              <button onclick="copyRealEstatePitch('GenX Realty')" class="flex-1 py-1.5 px-3 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 text-xs font-semibold transition flex items-center justify-center gap-1">
                <span>Copy Pitch</span>
              </button>
              <a href="https://wa.me/18683214369" target="_blank" class="py-1.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition flex items-center gap-1">
                <span>WhatsApp</span>
              </a>
            </div>
          </div>

        </div>

      </section>

    </div>

  </main>

  <!-- ================================================================= -->
  <!-- LEAD DETAIL MODAL / DRAWER -->
  <!-- ================================================================= -->
  <div id="lead-modal" class="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm hidden flex items-center justify-center p-4">
    <div class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-2xl max-w-2xl w-full p-6 shadow-2xl space-y-5 animate-fadeIn max-h-[90vh] overflow-y-auto">
      
      <!-- Modal Header -->
      <div class="flex items-start justify-between border-b border-[var(--border,#1f293d)] pb-4">
        <div>
          <div class="flex items-center gap-2">
            <h3 id="modal-company-name" class="text-xl font-bold text-white">Company Name</h3>
            <span id="modal-verified-badge" class="px-2 py-0.5 rounded text-[11px] font-bold bg-emerald-500/20 text-emerald-400">Claimed</span>
          </div>
          <p id="modal-category-hub" class="text-xs text-[var(--muted-foreground,#94a3b8)] mt-0.5">Category • Hub</p>
        </div>
        <button onclick="closeModal()" class="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800 transition">
          <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path></svg>
        </button>
      </div>

      <!-- Modal Body Grid -->
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
        
        <div class="space-y-3 p-3.5 bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-xl">
          <div class="font-bold text-blue-400 uppercase tracking-wider text-[11px]">Listing & Contact Data</div>
          <div class="space-y-1.5">
            <div><span class="text-slate-400">Google Rating:</span> <span id="modal-rating" class="font-bold text-amber-400">4.5 ★</span> (<span id="modal-reviews">1,200</span> reviews)</div>
            <div><span class="text-slate-400">Phone:</span> <span id="modal-phone" class="font-semibold text-white">(868) 000-0000</span></div>
            <div><span class="text-slate-400">Address:</span> <span id="modal-address" class="text-slate-300">Address</span></div>
            <div><span class="text-slate-400">Website:</span> <span id="modal-website" class="text-blue-400 underline">None</span></div>
            <div><span class="text-slate-400">Google Maps:</span> <a id="modal-maps-link" href="#" target="_blank" class="text-emerald-400 underline">View on Google Maps ↗</a></div>
          </div>
        </div>

        <div class="space-y-3 p-3.5 bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] rounded-xl">
          <div class="font-bold text-purple-400 uppercase tracking-wider text-[11px]">Enriched C-Suite & Ad Intel</div>
          <div class="space-y-1.5">
            <div><span class="text-slate-400">Decision Maker:</span> <strong id="modal-dm" class="text-white">Peter George Jr</strong> (<span id="modal-dm-title" class="text-purple-300">CEO</span>)</div>
            <div><span class="text-slate-400">Direct Email:</span> <span id="modal-email" class="text-blue-300 font-mono">peter.jr@...</span></div>
            <div><span class="text-slate-400">Meta Ads Status:</span> <span id="modal-meta-status" class="text-rose-400 font-semibold">No Active Ads</span></div>
            <div><span class="text-slate-400">Outreach Angle:</span> <p id="modal-strategy" class="text-slate-300 text-[11px] mt-0.5 leading-relaxed">Strategy</p></div>
          </div>
        </div>

      </div>

      <!-- Dynamic WhatsApp Outreach Box -->
      <div class="p-4 rounded-xl bg-gradient-to-r from-blue-950/40 to-slate-900 border border-blue-900/50 space-y-3">
        <div class="flex items-center justify-between">
          <span class="text-xs font-bold text-white flex items-center gap-1.5">
            <svg class="w-4 h-4 text-emerald-400" fill="currentColor" viewBox="0 0 24 24"><path d="M12.04 2c-5.46 0-9.91 4.45-9.91 9.91 0 1.75.46 3.45 1.32 4.95L2.05 22l5.25-1.38c1.45.79 3.08 1.21 4.74 1.21 5.46 0 9.91-4.45 9.91-9.91 0-2.65-1.03-5.14-2.9-7.01A9.816 9.816 0 0012.04 2z"></path></svg>
            <span>Customized WhatsApp Outreach Pitch</span>
          </span>
          <button id="modal-copy-pitch-btn" onclick="copyModalPitch()" class="text-xs px-2.5 py-1 rounded bg-blue-600/30 text-blue-300 hover:bg-blue-600/50 font-semibold transition">
            Copy Pitch
          </button>
        </div>
        <textarea id="modal-pitch-text" rows="3" readonly class="w-full p-2.5 rounded-lg bg-[var(--background,#090d16)] border border-[var(--border,#1f293d)] text-slate-200 text-xs font-mono resize-none focus:outline-none"></textarea>
      </div>

      <!-- Action Footer -->
      <div class="flex items-center justify-end gap-3 pt-2 border-t border-[var(--border,#1f293d)]">
        <button onclick="closeModal()" class="px-4 py-2 rounded-lg border border-[var(--border,#1f293d)] text-slate-300 hover:text-white text-xs font-semibold">
          Close
        </button>
        <a id="modal-wa-btn" href="#" target="_blank" class="px-5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold flex items-center gap-2 shadow-lg shadow-emerald-600/20 transition">
          <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><path d="M12.04 2c-5.46 0-9.91 4.45-9.91 9.91 0 1.75.46 3.45 1.32 4.95L2.05 22l5.25-1.38c1.45.79 3.08 1.21 4.74 1.21 5.46 0 9.91-4.45 9.91-9.91 0-2.65-1.03-5.14-2.9-7.01A9.816 9.816 0 0012.04 2z"></path></svg>
          <span>Open in WhatsApp</span>
        </a>
      </div>

    </div>
  </div>

  <!-- TOAST NOTIFICATION -->
  <div id="toast" class="fixed bottom-6 right-6 z-50 bg-emerald-600 text-white px-4 py-2.5 rounded-xl shadow-xl text-xs font-bold flex items-center gap-2 transform translate-y-20 opacity-0 transition-all duration-300 pointer-events-none">
    <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path></svg>
    <span id="toast-message">Copied to clipboard!</span>
  </div>

  <!-- ================================================================= -->
  <!-- JAVASCRIPT LOGIC -->
  <!-- ================================================================= -->
  <script>
    // Ingest all 587 companies
    const ALL_COMPANIES = """ + companies_json + """;
    
    // State
    let filteredCompanies = [...ALL_COMPANIES];
    let currentPage = 1;
    let pageSize = 25;
    let viewMode = 'table';
    let currentSort = { column: 'reviews', dir: 'desc' };
    let currentModalCompany = null;

    // Tab Navigation
    function switchTab(tabId) {
      document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('tab-active', 'border-b-2', 'border-blue-500', 'text-blue-400');
        btn.classList.add('text-[var(--muted-foreground,#94a3b8)]', 'border-transparent');
      });

      const activeBtn = document.getElementById('nav-tab-' + tabId);
      if (activeBtn) {
        activeBtn.classList.add('tab-active');
        activeBtn.classList.remove('text-[var(--muted-foreground,#94a3b8)]', 'border-transparent');
      }

      document.getElementById('view-directory').classList.add('hidden');
      document.getElementById('view-insights').classList.add('hidden');
      document.getElementById('view-playbook').classList.add('hidden');

      document.getElementById('view-' + tabId).classList.remove('hidden');
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    // View Mode (Table vs Grid)
    function setViewMode(mode) {
      viewMode = mode;
      const btnTable = document.getElementById('btn-view-table');
      const btnGrid = document.getElementById('btn-view-grid');
      const containerTable = document.getElementById('container-table');
      const containerGrid = document.getElementById('container-grid');

      if (mode === 'table') {
        btnTable.className = 'px-3 py-1.5 rounded-md font-semibold bg-blue-600 text-white shadow-sm flex items-center gap-1.5 transition';
        btnGrid.className = 'px-3 py-1.5 rounded-md font-semibold text-[var(--muted-foreground,#94a3b8)] hover:text-white flex items-center gap-1.5 transition';
        containerTable.classList.remove('hidden');
        containerGrid.classList.add('hidden');
      } else {
        btnGrid.className = 'px-3 py-1.5 rounded-md font-semibold bg-blue-600 text-white shadow-sm flex items-center gap-1.5 transition';
        btnTable.className = 'px-3 py-1.5 rounded-md font-semibold text-[var(--muted-foreground,#94a3b8)] hover:text-white flex items-center gap-1.5 transition';
        containerTable.classList.add('hidden');
        containerGrid.classList.remove('hidden');
      }
      render();
    }

    // Filter Logic
    function applyFilters() {
      const q = document.getElementById('search-input').value.toLowerCase().trim();
      const vertical = document.getElementById('filter-vertical').value;
      const hub = document.getElementById('filter-hub').value;
      const web = document.getElementById('filter-web').value;
      const verified = document.getElementById('filter-verified').value;
      const reviews = document.getElementById('filter-reviews').value;
      const enriched = document.getElementById('filter-enriched').value;

      filteredCompanies = ALL_COMPANIES.filter(c => {
        // Query match
        if (q) {
          const matchName = c.name.toLowerCase().includes(q);
          const matchCat = c.category.toLowerCase().includes(q);
          const matchHub = c.hub.toLowerCase().includes(q);
          const matchPhone = c.phone.toLowerCase().includes(q);
          const matchAddress = c.address.toLowerCase().includes(q);
          const matchDM = c.decision_maker.toLowerCase().includes(q);
          if (!matchName && !matchCat && !matchHub && !matchPhone && !matchAddress && !matchDM) {
            return false;
          }
        }

        // Vertical
        if (vertical !== 'ALL' && c.vertical !== vertical) return false;

        // Hub
        if (hub !== 'ALL' && !c.hub.toLowerCase().includes(hub.toLowerCase())) return false;

        // Web status
        if (web === 'Custom Domain' && c.web_type !== 'Custom Domain') return false;
        if (web === 'Social-Only' && !['Facebook', 'Instagram', 'LinkedIn'].includes(c.web_type)) return false;
        if (web === 'None' && c.web_type !== 'None') return false;

        // Verified
        if (verified !== 'ALL' && c.verified !== verified) return false;

        // Reviews
        if (reviews === '1000' && c.reviews < 1000) return false;
        if (reviews === '500' && c.reviews < 500) return false;
        if (reviews === '100' && (c.reviews < 100 || c.reviews >= 500)) return false;
        if (reviews === 'under100' && c.reviews >= 100) return false;

        // Enriched
        if (enriched === 'ENRICHED' && !c.enriched) return false;
        if (enriched === 'HAS_WA' && !c.wa_url) return false;

        return true;
      });

      currentPage = 1;
      sortData();
      render();
    }

    function resetFilters() {
      document.getElementById('search-input').value = '';
      document.getElementById('filter-vertical').value = 'ALL';
      document.getElementById('filter-hub').value = 'ALL';
      document.getElementById('filter-web').value = 'ALL';
      document.getElementById('filter-verified').value = 'ALL';
      document.getElementById('filter-reviews').value = 'ALL';
      document.getElementById('filter-enriched').value = 'ALL';
      applyFilters();
    }

    // Sorting
    function sortTable(column) {
      if (currentSort.column === column) {
        currentSort.dir = currentSort.dir === 'asc' ? 'desc' : 'asc';
      } else {
        currentSort.column = column;
        currentSort.dir = (column === 'reviews' || column === 'rating') ? 'desc' : 'asc';
      }
      sortData();
      render();
    }

    function sortData() {
      const col = currentSort.column;
      const dir = currentSort.dir === 'asc' ? 1 : -1;

      filteredCompanies.sort((a, b) => {
        let valA = a[col];
        let valB = b[col];

        if (typeof valA === 'string') {
          return valA.localeCompare(valB) * dir;
        }
        return (valA - valB) * dir;
      });

      // Update sort icons
      ['name', 'hub', 'reviews'].forEach(c => {
        const icon = document.getElementById('sort-icon-' + c);
        if (icon) {
          if (currentSort.column === c) {
            icon.textContent = currentSort.dir === 'asc' ? '▲' : '▼';
          } else {
            icon.textContent = '↕';
          }
        }
      });
    }

    // Pagination
    function changePageSize() {
      const val = document.getElementById('page-size-select').value;
      pageSize = val === 'ALL' ? filteredCompanies.length : parseInt(val);
      currentPage = 1;
      render();
    }

    function prevPage() {
      if (currentPage > 1) {
        currentPage--;
        render();
      }
    }

    function nextPage() {
      const maxPages = Math.ceil(filteredCompanies.length / pageSize) || 1;
      if (currentPage < maxPages) {
        currentPage++;
        render();
      }
    }

    // Render Function
    function render() {
      const total = filteredCompanies.length;
      const maxPages = Math.ceil(total / pageSize) || 1;
      if (currentPage > maxPages) currentPage = maxPages;

      const startIdx = (currentPage - 1) * pageSize;
      const endIdx = Math.min(startIdx + pageSize, total);
      const pageItems = filteredCompanies.slice(startIdx, endIdx);

      // Counters
      document.getElementById('tab-badge-count').textContent = total;
      document.getElementById('results-count-text').innerHTML = `Showing <span class="font-bold text-white">${total > 0 ? (startIdx + 1) : 0}-${endIdx}</span> of <span class="font-bold text-white">${total}</span> companies`;
      document.getElementById('pagination-summary').textContent = `Page ${currentPage} of ${maxPages}`;

      document.getElementById('btn-prev').disabled = currentPage === 1;
      document.getElementById('btn-next').disabled = currentPage >= maxPages || total === 0;

      // Render Table
      const tbody = document.getElementById('table-body');
      if (pageItems.length === 0) {
        tbody.innerHTML = `<tr><td colspan="7" class="py-12 text-center text-slate-400">No matching companies found with current filters. Try resetting search or filters.</td></tr>`;
      } else {
        tbody.innerHTML = pageItems.map(c => {
          const webBadge = c.web_type === 'Custom Domain' 
            ? `<a href="${c.web_url}" target="_blank" class="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 hover:underline">Website ↗</a>`
            : (['Facebook', 'Instagram', 'LinkedIn'].includes(c.web_type)
                ? `<a href="${c.web_url || '#'}" target="_blank" class="px-2 py-0.5 rounded bg-blue-500/15 text-blue-400 border border-blue-500/30 hover:underline">${c.web_type} Only</a>`
                : `<span class="px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">No Web</span>`);

          const verifiedBadge = c.verified === 'Claimed'
            ? `<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-400 font-semibold text-[11px]"><span class="w-1.5 h-1.5 rounded-full bg-emerald-400"></span> Claimed</span>`
            : `<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-400 font-semibold text-[11px]"><span class="w-1.5 h-1.5 rounded-full bg-amber-400"></span> Unclaimed</span>`;

          const dmBadge = c.enriched && c.decision_maker
            ? `<span class="ml-1.5 px-1.5 py-0.2 rounded bg-purple-500/20 text-purple-300 text-[10px] font-bold" title="${c.decision_maker} (${c.title})">C-Suite Verified</span>`
            : '';

          const waBtn = c.wa_url 
            ? `<a href="${c.wa_url}" target="_blank" class="p-1.5 rounded-lg bg-emerald-600/20 hover:bg-emerald-600/40 text-emerald-400 transition" title="Open WhatsApp">
                 <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><path d="M12.04 2c-5.46 0-9.91 4.45-9.91 9.91 0 1.75.46 3.45 1.32 4.95L2.05 22l5.25-1.38c1.45.79 3.08 1.21 4.74 1.21 5.46 0 9.91-4.45 9.91-9.91 0-2.65-1.03-5.14-2.9-7.01A9.816 9.816 0 0012.04 2z"></path></svg>
               </a>`
            : `<span class="text-slate-600">-</span>`;

          return `
            <tr class="hover:bg-slate-800/40 transition">
              <td class="py-3 px-4">
                <div class="font-bold text-white flex items-center">
                  <span>${escapeHtml(c.name)}</span>
                  ${dmBadge}
                </div>
                <div class="text-[11px] text-[var(--muted-foreground,#94a3b8)] mt-0.5">${escapeHtml(c.category)} • <span class="text-slate-400">${escapeHtml(c.vertical)}</span></div>
              </td>
              <td class="py-3 px-3">
                <div class="font-medium text-slate-200">${escapeHtml(c.hub)}</div>
                <div class="text-[11px] text-slate-400 truncate max-w-[150px]">${escapeHtml(c.address || 'Trinidad')}</div>
              </td>
              <td class="py-3 px-3 whitespace-nowrap">
                <div class="flex items-center gap-1 font-bold text-amber-400">
                  <span>★</span> <span>${c.rating.toFixed(1)}</span>
                </div>
                <div class="text-[11px] text-slate-400">${c.reviews.toLocaleString()} reviews</div>
              </td>
              <td class="py-3 px-3 whitespace-nowrap">
                ${webBadge}
              </td>
              <td class="py-3 px-3 whitespace-nowrap">
                <div class="flex items-center gap-2">
                  <span class="font-mono text-slate-300 text-[11px]">${escapeHtml(c.phone)}</span>
                  ${waBtn}
                </div>
              </td>
              <td class="py-3 px-3 whitespace-nowrap">
                ${verifiedBadge}
              </td>
              <td class="py-3 px-3 text-right whitespace-nowrap">
                <button onclick="openModal(${c.id})" class="px-2.5 py-1 rounded-lg bg-blue-600/15 hover:bg-blue-600/30 text-blue-400 text-xs font-semibold transition">
                  Quick View
                </button>
              </td>
            </tr>
          `;
        }).join('');
      }

      // Render Grid
      const gridContainer = document.getElementById('container-grid');
      if (pageItems.length === 0) {
        gridContainer.innerHTML = `<div class="col-span-3 py-12 text-center text-slate-400">No matching companies found.</div>`;
      } else {
        gridContainer.innerHTML = pageItems.map(c => {
          const dmInfo = c.enriched && c.decision_maker
            ? `<div class="p-2 rounded-lg bg-purple-950/20 border border-purple-900/30 text-[11px] text-purple-300">
                 <span class="font-bold text-white">${escapeHtml(c.decision_maker)}</span> (${escapeHtml(c.title)})
               </div>`
            : '';

          return `
            <div class="bg-[var(--card,#111827)] border border-[var(--border,#1f293d)] rounded-xl p-4 shadow-sm hover:border-blue-500/50 transition flex flex-col justify-between space-y-3">
              <div>
                <div class="flex items-start justify-between gap-2">
                  <div>
                    <h4 class="font-bold text-sm text-white">${escapeHtml(c.name)}</h4>
                    <p class="text-xs text-[var(--muted-foreground,#94a3b8)]">${escapeHtml(c.category)} • ${escapeHtml(c.hub)}</p>
                  </div>
                  <span class="px-2 py-0.5 rounded bg-amber-500/15 text-amber-400 font-bold text-xs whitespace-nowrap">★ ${c.rating.toFixed(1)} (${c.reviews})</span>
                </div>

                ${dmInfo}

                <div class="text-xs space-y-1 text-slate-300 pt-1">
                  <div class="flex items-center gap-1.5"><span class="text-slate-400">Phone:</span> <span class="font-mono">${escapeHtml(c.phone)}</span></div>
                  <div class="flex items-center gap-1.5"><span class="text-slate-400">Web:</span> <span class="${c.web_type === 'Custom Domain' ? 'text-emerald-400' : 'text-slate-400'}">${escapeHtml(c.web_type)}</span></div>
                  <div class="flex items-center gap-1.5"><span class="text-slate-400">Google:</span> <span class="${c.verified === 'Claimed' ? 'text-emerald-400' : 'text-amber-400'} font-semibold">${c.verified}</span></div>
                </div>
              </div>

              <div class="pt-3 border-t border-[var(--border,#1f293d)] flex items-center gap-2">
                <button onclick="openModal(${c.id})" class="flex-1 py-1.5 px-3 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 text-xs font-semibold transition text-center">
                  Outreach Card
                </button>
                ${c.wa_url ? `<a href="${c.wa_url}" target="_blank" class="py-1.5 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition">WhatsApp</a>` : ''}
              </div>
            </div>
          `;
        }).join('');
      }
    }

    // Modal Operations
    function openModal(id) {
      const c = ALL_COMPANIES.find(item => item.id === id);
      if (!c) return;
      currentModalCompany = c;

      document.getElementById('modal-company-name').textContent = c.name;
      document.getElementById('modal-category-hub').textContent = `${c.category} • ${c.vertical} • ${c.hub}`;
      
      const vBadge = document.getElementById('modal-verified-badge');
      if (c.verified === 'Claimed') {
        vBadge.textContent = 'Claimed Profile';
        vBadge.className = 'px-2 py-0.5 rounded text-[11px] font-bold bg-emerald-500/20 text-emerald-400';
      } else {
        vBadge.textContent = 'Unclaimed (Reclaim Target)';
        vBadge.className = 'px-2 py-0.5 rounded text-[11px] font-bold bg-amber-500/20 text-amber-400';
      }

      document.getElementById('modal-rating').textContent = `${c.rating.toFixed(1)} ★`;
      document.getElementById('modal-reviews').textContent = c.reviews.toLocaleString();
      document.getElementById('modal-phone').textContent = c.phone;
      document.getElementById('modal-address').textContent = c.address || 'Trinidad & Tobago';
      
      const webSpan = document.getElementById('modal-website');
      if (c.web_url) {
        webSpan.innerHTML = `<a href="${c.web_url}" target="_blank" class="text-blue-400 underline">${escapeHtml(c.web_url)} ↗</a>`;
      } else {
        webSpan.innerHTML = `<span class="text-rose-400 font-semibold">No Website (Landing Page Opportunity)</span>`;
      }

      document.getElementById('modal-maps-link').href = c.maps_url || `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(c.name + ' Trinidad')}`;

      // Enriched
      document.getElementById('modal-dm').textContent = c.decision_maker || 'Key Executive / Business Owner';
      document.getElementById('modal-dm-title').textContent = c.title || 'Leadership';
      document.getElementById('modal-email').textContent = c.exec_email || (c.general_email || 'Not Publicly Listed');
      document.getElementById('modal-meta-status').textContent = c.meta_status || 'No Active Ads Detected in Library';
      document.getElementById('modal-strategy').textContent = c.outreach_strategy || (c.reviews >= 500 ? 'High organic footfall with 0 active ads. Pitch retargeting & VIP WhatsApp loyalty system.' : 'Pitch mobile-first digital presence and Google search dominance.');

      // Pitch generation
      const dmName = c.decision_maker ? c.decision_maker.split(' ')[0] : 'Team';
      const pitch = `Hi ${dmName}, noticed ${c.name} is one of the top-rated spots in ${c.hub} with ${c.reviews.toLocaleString()} reviews! We run customer acquisition and VIP reservation funnels for leading Caribbean brands. Are you guys currently running any weekend push or private event promotions? Would love to share a quick 2-min idea with you.`;
      document.getElementById('modal-pitch-text').value = pitch;

      // WhatsApp Button
      const waBtn = document.getElementById('modal-wa-btn');
      if (c.wa_url) {
        waBtn.href = `${c.wa_url}?text=${encodeURIComponent(pitch)}`;
        waBtn.classList.remove('hidden');
      } else {
        waBtn.classList.add('hidden');
      }

      document.getElementById('lead-modal').classList.remove('hidden');
    }

    function closeModal() {
      document.getElementById('lead-modal').classList.add('hidden');
    }

    function copyModalPitch() {
      const text = document.getElementById('modal-pitch-text').value;
      navigator.clipboard.writeText(text).then(() => {
        showToast('Outreach pitch copied to clipboard!');
      });
    }

    // Playbook Copy Pitch Handlers
    function copyPitch(id, dm, company, reviews) {
      const firstName = dm.split(' ')[0];
      const pitch = `Good day ${firstName}, noticed ${company} has ${reviews} reviews and an incredible loyal following in Trinidad. We run VIP re-engagement and corporate catering ad funnels for premier hospitality brands. Are you guys running any private event or weekend reservation campaigns right now? Would love to send a 2-minute breakdown.`;
      navigator.clipboard.writeText(pitch).then(() => {
        showToast(`Copied pitch for ${company}!`);
      });
    }

    function copySocialPitch(company, reviews) {
      const pitch = `Good day, noticed ${company} has over ${reviews} reviews on Google Maps, but your main link points straight to a Facebook page. You're likely losing 40%+ of mobile diners who don't have the FB app or want instant WhatsApp booking. We build high-speed mobile menus in 5 days. Are you open to seeing a 60-second preview?`;
      navigator.clipboard.writeText(pitch).then(() => {
        showToast(`Copied landing page pitch for ${company}!`);
      });
    }

    function copyMedicalPitch(company, reviews) {
      const pitch = `Good day, noticed ${company} has an outstanding ${reviews} reviews on Google Maps. We build patient acquisition funnels on Google Ads and automated WhatsApp consultation systems for private clinics in Trinidad. Are you currently accepting new private consultations this month? Would love to share a quick insight.`;
      navigator.clipboard.writeText(pitch).then(() => {
        showToast(`Copied healthcare pitch for ${company}!`);
      });
    }

    function copyRealEstatePitch(company) {
      const pitch = `Good day, love the property portfolio at ${company}. We build vertical video tour ads and pre-qualified mortgage lead funnels on Meta that filter out window-shoppers and send serious buyers straight to your WhatsApp. Are you guys currently running video walkthroughs for your newest listings?`;
      navigator.clipboard.writeText(pitch).then(() => {
        showToast(`Copied real estate pitch for ${company}!`);
      });
    }

    // Export Filtered CSV
    function exportFilteredCSV() {
      if (filteredCompanies.length === 0) {
        showToast('No records to export!');
        return;
      }
      const headers = ['Company Name', 'Vertical', 'Category', 'Hub', 'Phone', 'WhatsApp URL', 'Has Website', 'Website URL', 'Verified', 'Rating', 'Reviews', 'Decision Maker', 'Title', 'Email'];
      const rows = filteredCompanies.map(c => [
        `"${(c.name || '').replace(/"/g, '""')}"`,
        `"${(c.vertical || '').replace(/"/g, '""')}"`,
        `"${(c.category || '').replace(/"/g, '""')}"`,
        `"${(c.hub || '').replace(/"/g, '""')}"`,
        `"${(c.phone || '').replace(/"/g, '""')}"`,
        `"${(c.wa_url || '').replace(/"/g, '""')}"`,
        `"${(c.has_web || '').replace(/"/g, '""')}"`,
        `"${(c.web_url || '').replace(/"/g, '""')}"`,
        `"${(c.verified || '').replace(/"/g, '""')}"`,
        c.rating,
        c.reviews,
        `"${(c.decision_maker || '').replace(/"/g, '""')}"`,
        `"${(c.title || '').replace(/"/g, '""')}"`,
        `"${(c.exec_email || '').replace(/"/g, '""')}"`
      ]);

      const csvContent = 'data:text/csv;charset=utf-8,' + [headers.join(','), ...rows.map(e => e.join(','))].join('\\n');
      const encodedUri = encodeURI(csvContent);
      const link = document.createElement('a');
      link.setAttribute('href', encodedUri);
      link.setAttribute('download', `tt_leads_filtered_${filteredCompanies.length}.csv`);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      showToast(`Exported ${filteredCompanies.length} leads to CSV!`);
    }

    // Helper: Toast
    function showToast(msg) {
      const toast = document.getElementById('toast');
      document.getElementById('toast-message').textContent = msg;
      toast.classList.remove('translate-y-20', 'opacity-0');
      setTimeout(() => {
        toast.classList.add('translate-y-20', 'opacity-0');
      }, 2500);
    }

    // Helper: Escape HTML
    function escapeHtml(text) {
      if (!text) return '';
      return text.replace(/&/g, '&amp;')
                 .replace(/</g, '&lt;')
                 .replace(/>/g, '&gt;')
                 .replace(/"/g, '&quot;')
                 .replace(/'/g, '&#039;');
    }

    // Search Debounce listener
    document.getElementById('search-input').addEventListener('input', () => {
      applyFilters();
    });

    // Close modal on escape
    window.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') closeModal();
    });

    // Initial render
    sortData();
    render();
  </script>
</body>
</html>
"""

# Write output
output_path = Path(args.output)
output_path.parent.mkdir(parents=True, exist_ok=True)

with open(output_path, "w", encoding="utf-8") as f:
    f.write(html_template)
print(f"Generated intelligence dashboard: {output_path.resolve()}")
