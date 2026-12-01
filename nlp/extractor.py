from __future__ import annotations
# nlp/extractor.py
import os
import re
import json
import logging
from datetime import datetime
from nlp.skill_matcher import find_skills
from nlp.spacy_loader import get_nlp

logger = logging.getLogger(__name__)

# Common date patterns for experience/education
DATE_PATTERNS = [
    r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}',
    r'\d{1,2}/\d{4}',
    r'\d{4}[-/]\d{1,2}',
    r'(?:Present|Current|Now|Till\s+Date)',
    r'\d{4}\s*[-–—]\s*(?:\d{4}|Present|Current|Now)',
    r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}\s*[-–—]\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}',
]

# Section headers for experience/education
EXPERIENCE_HEADERS = [
    r'work\s+experience', r'professional\s+experience', r'employment\s+history',
    r'career\s+history', r'work\s+history', r'experience', r'employment'
]

EDUCATION_HEADERS = [
    r'education', r'academic\s+background', r'qualifications?',
    r'academic\s+qualifications?', r'degrees?'
]

# Common company suffixes
COMPANY_SUFFIXES = [
    'inc', 'incorporated', 'corp', 'corporation', 'llc', 'ltd', 'limited',
    'pvt', 'private', 'gmbh', 'co', 'company', 'group', 'solutions',
    'technologies', 'tech', 'systems', 'services', 'consulting'
]


def extract_name(text):
    """First PERSON entity from the top 1500 chars (where the name lives)."""
    nlp = get_nlp()
    if not nlp:
        return 'N/A'
    for ent in nlp(text[:1500]).ents:
        if ent.label_ == 'PERSON':
            return ent.text.strip()
    return 'N/A'


def extract_email(text):
    m = re.search(r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b', text)
    return m.group(0) if m else 'N/A'


def extract_phone(text):
    """Handles Indian (+91 XXXXX XXXXX) and international formats."""
    m = re.search(r'(\+?\d[\d\s\-().]{7,}\d)', text)
    return m.group(0).strip() if m else 'N/A'


def _normalize_date(date_str: str) -> str:
    """Normalize various date formats to a consistent string."""
    date_str = date_str.strip()
    # Already in a good format
    return date_str


def _parse_duration(start_str: str, end_str: str) -> float | None:
    """Parse start and end dates to compute duration in years."""
    try:
        # Try to extract years
        start_year = None
        end_year = None
        
        for year_match in re.finditer(r'\b(19|20)\d{2}\b', start_str):
            start_year = int(year_match.group())
            break
        
        for year_match in re.finditer(r'\b(19|20)\d{2}\b', end_str):
            end_year = int(year_match.group())
            break
        
        if start_year and end_year:
            return round(end_year - start_year + 0.5, 1)  # Approximate
        elif start_year:
            current_year = datetime.now().year
            return round(current_year - start_year + 0.5, 1)
    except Exception:
        pass
    return None


def _extract_company_name(text: str, nlp) -> str | None:
    """Extract company name using NER (ORG entities) and heuristics."""
    if not nlp:
        return None
    doc = nlp(text)
    # Look for ORG entities
    for ent in doc.ents:
        if ent.label_ == 'ORG':
            # Filter out common non-company ORGs
            lower = ent.text.lower()
            if not any(skip in lower for skip in ['university', 'college', 'institute', 'school', 'academy']):
                return ent.text.strip()
    return None


def _extract_job_title(text: str, nlp) -> str | None:
    """Extract job title using patterns and NER."""
    # Common job title patterns
    title_patterns = [
        r'\b(?:Senior|Junior|Lead|Principal|Staff|Head\s+of|Director|VP|Vice\s+President)\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b',
        r'\b(?:Software|Data|ML|AI|DevOps|Cloud|Backend|Frontend|Full\s+Stack|Mobile|Web)\s+(?:Engineer|Developer|Scientist|Analyst|Architect)\b',
        r'\b(?:Project|Product|Program|Engineering)\s+Manager\b',
        r'\b(?:QA|Test|Automation)\s+(?:Engineer|Analyst|Lead)\b',
        r'\b(?:System|Network|Database|Security)\s+(?:Administrator|Engineer|Analyst)\b',
    ]
    
    for pat in title_patterns:
        match = re.search(pat, text, re.IGNORECASE)
        if match:
            return match.group(0).strip()
    
    return None


def extract_education(text: str) -> list[dict]:
    """
    Extract structured education information.
    Returns list of dicts with: degree, institution, year, raw_text
    """
    nlp = get_nlp()
    results = []
    
    # Find education section
    lines = text.split('\n')
    edu_section_lines = []
    in_edu_section = False
    
    for i, line in enumerate(lines):
        line_lower = line.lower().strip()
        # Check if this line is an education section header
        if any(re.search(h, line_lower) for h in EDUCATION_HEADERS):
            in_edu_section = True
            continue
        # Check if we hit another major section
        if in_edu_section and line_lower and not line.startswith(' ') and not line.startswith('\t'):
            if any(re.search(h, line_lower) for h in EXPERIENCE_HEADERS + ['skills', 'projects', 'certifications']):
                break
        if in_edu_section:
            edu_section_lines.append(line)
    
    # If no clear section found, use whole text
    search_text = '\n'.join(edu_section_lines) if edu_section_lines else text
    
    # Degree patterns
    degree_patterns = [
        r'\b(?:B\.?Tech|B\.?E\.?|B\.?Sc|B\.?Com|B\.?A\.?|Bachelor(?:\'s)?|B\.S\.?)\.?\s*(?:in|of)?\s*([A-Za-z\s&]+)',
        r'\b(?:M\.?Tech|M\.?E\.?|M\.?Sc|M\.?Com|M\.?A\.?|M\.?B\.?A\.?|Master(?:\'s)?|M\.S\.?)\.?\s*(?:in|of)?\s*([A-Za-z\s&]+)',
        r'\b(?:Ph\.?D\.?|Doctorate)\.?\s*(?:in|of)?\s*([A-Za-z\s&]+)',
        r'\b(?:Diploma|Associate\s+Degree)\.?\s*(?:in|of)?\s*([A-Za-z\s&]+)',
    ]
    
    # Institution patterns
    inst_patterns = [
        r'\b(?:University|Institute|College|IIT|NIT|BITS|MIT|Stanford|Harvard|Berkeley|CMU|Georgia\s+Tech)\b[^,\n]*',
    ]
    
    # Year patterns
    year_pattern = r'\b(19|20)\d{2}\b'
    
    # Split into potential education entries (by line or double newline)
    entries = re.split(r'\n\s*\n|\n(?=[A-Z])', search_text)
    
    for entry in entries:
        entry = entry.strip()
        if len(entry) < 10:
            continue
            
        degree = None
        institution = None
        year = None
        
        # Extract degree
        for pat in degree_patterns:
            match = re.search(pat, entry, re.IGNORECASE)
            if match:
                degree = match.group(0).strip()
                break
        
        # Extract institution
        for pat in inst_patterns:
            match = re.search(pat, entry, re.IGNORECASE)
            if match:
                institution = match.group(0).strip()
                break
        
        # If no institution found via pattern, try NER
        if not institution and nlp:
            doc = nlp(entry)
            for ent in doc.ents:
                if ent.label_ == 'ORG':
                    lower = ent.text.lower()
                    if any(edu_kw in lower for edu_kw in ['university', 'college', 'institute', 'iit', 'nit', 'bits', 'school']):
                        institution = ent.text.strip()
                        break
        
        # Extract year
        year_matches = list(re.finditer(year_pattern, entry))
        if year_matches:
            # Take the last year mentioned (graduation year)
            year = int(year_matches[-1].group())
        
        if degree or institution:
            results.append({
                'degree': degree,
                'institution': institution,
                'year': year,
                'raw_text': entry[:200]
            })
    
    # Fallback: simple keyword-based extraction if structured extraction failed
    if not results:
        keywords = [
            'b.tech', 'b.e.', 'b.sc', 'b.com', 'm.tech', 'm.sc', 'm.e.', 'mba',
            'bachelor', 'master', 'ph.d', 'diploma', 'university', 'college',
            'institute', 'iit', 'nit', 'bits',
        ]
        for line in text.lower().split('\n'):
            if any(kw in line for kw in keywords):
                results.append({
                    'degree': None,
                    'institution': None,
                    'year': None,
                    'raw_text': line.strip()[:200]
                })
    
    return results[:5] if results else []


def extract_experience(text: str) -> dict:
    """
    Extract structured work experience information.
    Returns dict with:
      - total_years: best numeric estimate (float | None)
      - level: fresher | junior | mid | senior | unknown
      - details: list of dicts with company, title, duration, description, start_date, end_date
    """
    nlp = get_nlp()
    details = []
    
    # Find experience section
    lines = text.split('\n')
    exp_section_lines = []
    in_exp_section = False
    
    for i, line in enumerate(lines):
        line_lower = line.lower().strip()
        if any(re.search(h, line_lower) for h in EXPERIENCE_HEADERS):
            in_exp_section = True
            continue
        if in_exp_section and line_lower and not line.startswith(' ') and not line.startswith('\t'):
            if any(re.search(h, line_lower) for h in EDUCATION_HEADERS + ['skills', 'projects', 'certifications', 'education']):
                break
        if in_exp_section:
            exp_section_lines.append(line)
    
    search_text = '\n'.join(exp_section_lines) if exp_section_lines else text
    
    # Split into potential job entries
    # Look for date ranges as delimiters
    date_range_pattern = r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}\s*[-–—]\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}|(?:19|20)\d{2}\s*[-–—]\s*(?:(?:19|20)\d{2}|Present|Current|Now)'
    
    # Split by date ranges or double newlines
    entries = re.split(r'\n\s*\n', search_text)
    
    # If that doesn't work well, try splitting by lines that look like job headers
    if len(entries) <= 1:
        entries = [search_text]
    
    all_years = []
    
    for entry in entries:
        entry = entry.strip()
        if len(entry) < 20:
            continue
        
        # Extract date range
        date_match = re.search(date_range_pattern, entry, re.IGNORECASE)
        start_date = None
        end_date = None
        duration_years = None
        
        if date_match:
            date_str = date_match.group(0)
            parts = re.split(r'\s*[-–—]\s*', date_str)
            if len(parts) == 2:
                start_date = _normalize_date(parts[0])
                end_date = _normalize_date(parts[1])
                duration_years = _parse_duration(parts[0], parts[1])
                if duration_years:
                    all_years.append(duration_years)
        
        # Extract company
        company = _extract_company_name(entry, nlp)
        
        # Extract job title
        title = _extract_job_title(entry, nlp)
        
        # If no title found, try first line
        if not title:
            first_line = entry.split('\n')[0].strip()
            if len(first_line) < 80 and not re.search(r'\b(?:and|or|with|in|at|the|a|an)\b', first_line.lower()):
                title = first_line
        
        # Description is the rest of the entry
        description = entry
        if date_match:
            description = description.replace(date_match.group(0), '').strip()
        if company:
            description = description.replace(company, '').strip()
        if title:
            description = description.replace(title, '').strip()
        
        # Clean up description
        description = re.sub(r'\s+', ' ', description).strip()
        
        if company or title or duration_years:
            details.append({
                'company': company,
                'title': title,
                'duration': f"{start_date} - {end_date}" if start_date or end_date else None,
                'start_date': start_date,
                'end_date': end_date,
                'duration_years': duration_years,
                'description': description[:500] if description else None
            })
    
    # Calculate total years from explicit mentions
    patterns = [
        r'(\d+)\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:experience|exp)',
        r'(\d+)\+?\s*(?:years?|yrs?)\s+(?:in|at|with|of)',
        r'experience\s+of\s+(\d+)\+?\s*(?:years?|yrs?)',
        r'over\s+(\d+)\s+(?:years?|yrs?)',
    ]
    raw, nums = [], []
    for pat in patterns:
        for m in re.finditer(pat, text.lower()):
            raw.append(m.group(0).strip())
            try: nums.append(int(m.group(1)))
            except (IndexError, ValueError): pass
    
    explicit_total = max(nums) if nums else None
    
    # Also sum up duration_years from details
    detail_total = sum(d['duration_years'] for d in details if d['duration_years'])
    
    # Use the maximum of explicit, detail sum, or explicit if detail_total is too small
    if detail_total > 0:
        total = max(explicit_total or 0, detail_total)
    else:
        total = explicit_total
    
    tl = text.lower()
    if any(kw in tl for kw in ['fresher','fresh graduate','0 years','entry level','no experience']):
        level = 'fresher'
    elif total is not None:
        level = 'junior' if total <= 2 else ('mid' if total <= 5 else 'senior')
    elif any(kw in tl for kw in ['senior','lead','principal','staff','head of']):
        level = 'senior'
    elif any(kw in tl for kw in ['junior','associate','intern','trainee']):
        level = 'junior'
    else:
        level = 'unknown'
    
    return {
        'total_years': round(total, 1) if total else None,
        'level': level,
        'raw_matches': list(set(raw)),
        'details': details
    }


def extract_all_features(text):
    return {
        'name':       extract_name(text),
        'email':      extract_email(text),
        'phone':      extract_phone(text),
        'skills':     find_skills(text),
        'education':  extract_education(text),
        'experience': extract_experience(text),
        'location':   extract_location(text),
        'full_text':  text,
    }


def extract_location(text: str) -> str | None:
    """Extract location (city, state, country) from resume text."""
    nlp = get_nlp()
    if not nlp:
        return None
    
    # Look for GPE (Geo-Political Entity) and LOC (Location) entities in the first 2000 chars
    # where contact info usually appears
    doc = nlp(text[:2000])
    locations = []
    for ent in doc.ents:
        if ent.label_ in ('GPE', 'LOC'):
            locations.append(ent.text.strip())
    
    # Also look for common location patterns
    location_patterns = [
        r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*),\s*([A-Z]{2}|[A-Z][a-z]+)\b',  # City, State
        r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*),\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b',  # City, Country
    ]
    
    for pat in location_patterns:
        matches = re.findall(pat, text[:2000])
        for match in matches:
            loc = ', '.join(match) if isinstance(match, tuple) else match
            locations.append(loc)
    
    # Return the most specific location (usually the first one found in contact info)
    if locations:
        # Prefer city, state/country format
        for loc in locations:
            if ',' in loc:
                return loc
        return locations[0]
    
    return None


if __name__ == '__main__':
    processed_file = '../data/processed/sample_resume.json'
    if os.path.exists(processed_file):
        with open(processed_file) as f:
            data = json.load(f)
        features = extract_all_features(data['text'])
        print(json.dumps(features, indent=2, default=str))
    else:
        print(f"Run scripts/preprocess_all.py first.")