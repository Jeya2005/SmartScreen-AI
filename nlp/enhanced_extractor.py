# nlp/enhanced_extractor.py
"""
Enhanced resume extractor using Nemotron Parse 2.0 for document structure.

This module uses the layout-aware output from Nemotron Parse 2.0
to improve section detection, experience extraction, and overall parsing quality.
"""

from __future__ import annotations
import re
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from nlp.skill_matcher import find_skills
from nlp.spacy_loader import get_nlp
from nlp.nemotron_parse import (
    parse_document, ParsedElement, ParsedPage, NemotronParseResult
)

logger = logging.getLogger(__name__)

# Section header keywords for classification
SECTION_KEYWORDS = {
    'experience': [
        'experience', 'work experience', 'professional experience', 'employment history',
        'career history', 'work history', 'employment', 'internship', 'internships',
        'project experience', 'relevant experience'
    ],
    'education': [
        'education', 'academic background', 'qualifications', 'academic qualifications',
        'degrees', 'academic'
    ],
    'skills': [
        'skills', 'technical skills', 'core skills', 'tools', 'platforms',
        'technologies', 'competencies', 'expertise'
    ],
    'projects': [
        'projects', 'academic projects', 'personal projects', 'key projects',
        'project highlights'
    ],
    'certifications': [
        'certifications', 'certificates', 'licenses', 'credentials'
    ],
    'summary': [
        'profile', 'summary', 'objective', 'profile / objective', 'about me',
        'professional summary', 'career objective'
    ],
    'header': [
        'contact', 'personal details', 'personal information'
    ]
}

# Common company suffixes
COMPANY_SUFFIXES = [
    'inc', 'incorporated', 'corp', 'corporation', 'llc', 'ltd', 'limited',
    'pvt', 'private', 'gmbh', 'co', 'company', 'group', 'solutions',
    'technologies', 'tech', 'systems', 'services', 'consulting'
]

# Words that indicate a section header, not a company
SECTION_HEADER_WORDS = {
    'internship', 'project', 'experience', 'education', 'skills', 'projects',
    'certifications', 'profile', 'summary', 'objective', 'academic', 'coursework',
    'achievements', 'awards', 'publications', 'languages', 'interests',
    'training', 'volunteer', 'leadership', 'activities'
}

# Date patterns
DATE_RANGE_PATTERN = r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}\s*[-–—]\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}|(?:19|20)\d{2}\s*[-–—]\s*(?:(?:19|20)\d{2}|Present|Current|Now|Till\s+Date)'
SINGLE_DATE_PATTERN = r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}\b|\b(?:19|20)\d{2}\b'

# Words that should NOT be treated as company names
NON_COMPANY_WORDS = {
    'vansh', 'dhule', 'pune', 'maharashtra', 'india', 'linkedin', 'github',
    'email', 'phone', 'mobile', 'address', 'location', 'profile', 'summary',
    'objective', 'education', 'experience', 'skills', 'projects', 'certifications',
    'university', 'college', 'institute', 'school', 'academy', 'b.tech', 'b.e.',
    'm.tech', 'm.e.', 'phd', 'ph.d', 'bachelor', 'master', 'degree', 'coursework',
    'achievement', 'grade', 'gpa', 'cgpa', 'percentage', 'marks'
}


@dataclass
class Section:
    """Represents a detected document section."""
    name: str
    elements: List[ParsedElement]
    start_order: int
    end_order: int


def _classify_element_semantic(element: ParsedElement) -> str:
    """Classify an element's semantic section based on its text and class."""
    text_lower = element.text.lower().strip()
    semantic = element.semantic_class.lower()
    
    # If already classified by Nemotron
    if semantic in ('section-header', 'header'):
        for section_name, keywords in SECTION_KEYWORDS.items():
            if any(kw in text_lower for kw in keywords):
                return section_name
    
    # Check text content for section headers
    for section_name, keywords in SECTION_KEYWORDS.items():
        if any(kw in text_lower for kw in keywords):
            return section_name
    
    return 'unknown'


def _detect_sections(pages: List[ParsedPage]) -> List[Section]:
    """Detect document sections from parsed pages."""
    sections = []
    current_section = 'header'
    current_elements = []
    section_start_order = 0
    
    all_elements = []
    for page in pages:
        for elem in page.elements:
            all_elements.append(elem)
    
    # Sort by page and reading order
    all_elements.sort(key=lambda e: (e.page_number, e.reading_order))
    
    for idx, elem in enumerate(all_elements):
        section_name = _classify_element_semantic(elem)
        
        # If this is a section header and different from current
        if elem.semantic_class.lower() in ('section-header', 'header') and section_name != 'unknown':
            # Save previous section
            if current_elements:
                sections.append(Section(
                    name=current_section,
                    elements=current_elements,
                    start_order=section_start_order,
                    end_order=idx - 1
                ))
            # Start new section
            current_section = section_name
            current_elements = [elem]
            section_start_order = idx
        else:
            current_elements.append(elem)
    
    # Don't forget the last section
    if current_elements:
        sections.append(Section(
            name=current_section,
            elements=current_elements,
            start_order=section_start_order,
            end_order=len(all_elements) - 1
        ))
    
    return sections


def _extract_section_text(section: Section) -> str:
    """Extract combined text from a section's elements."""
    return '\n'.join(elem.text for elem in section.elements)


def _is_non_company(word: str) -> bool:
    """Check if a word/phrase should not be treated as a company."""
    word_lower = word.lower().strip()
    return word_lower in NON_COMPANY_WORDS


def _extract_company_from_text(text: str, nlp) -> Optional[str]:
    """Extract company name from text using NER and heuristics."""
    if not nlp:
        return None
    
    doc = nlp(text)
    
    # FIRST: Try the "Title – Company" dash pattern (most reliable for resumes)
    dash_parts = re.split(r'\s*[–—-]\s*', text)
    if len(dash_parts) >= 2:
        potential_company = dash_parts[1].strip()
        # Clean up: remove date lines, emoji lines, and everything after newlines that look like dates
        # Take only the first line that doesn't look like a date
        lines = potential_company.split('\n')
        clean_lines = []
        for line in lines:
            line = line.strip()
            if not line:
                continue
            # Skip date lines, emoji lines
            if re.search(DATE_RANGE_PATTERN, line, re.IGNORECASE):
                continue
            if re.search(r'^[\s\S]*[📅📆📍📞✉️🔗]', line):
                continue
            clean_lines.append(line)
            # Only take the first non-date line as company
            if len(clean_lines) >= 1:
                break
        if clean_lines:
            potential_company = clean_lines[0]
        else:
            potential_company = lines[0] if lines else potential_company
        
        if (not re.search(DATE_RANGE_PATTERN, potential_company, re.IGNORECASE) and
            not _is_non_company(potential_company) and
            len(potential_company) > 3):
            # Check for job title keywords - but be careful with words that can appear in company names
            title_keywords = ['engineer', 'developer', 'analyst', 'manager', 'scientist', 
                            'researcher', 'lead', 'senior', 'junior', 'principal', 'staff', 'head',
                            'director', 'vp', 'vice president', 'architect', 'consultant']
            lower_company = potential_company.lower()
            is_title = False
            for kw in title_keywords:
                if re.search(r'\b' + re.escape(kw) + r'\b', lower_company):
                    is_title = True
                    break
            if re.search(r'\b(intern|trainee|apprentice)\b', lower_company):
                if not re.search(r'\b(internship|program|programme)\b', lower_company):
                    is_title = True
            if not is_title:
                return potential_company
    
    # SECOND: Try "at Company" pattern
    at_match = re.search(r'\bat\s+([^,\n]+)', text, re.IGNORECASE)
    if at_match:
        potential_company = at_match.group(1).strip()
        if (not re.search(DATE_RANGE_PATTERN, potential_company, re.IGNORECASE) and
            not _is_non_company(potential_company) and
            len(potential_company) > 3):
            return potential_company
    
    # THIRD: Try ORG entities, but filter out job titles
    for ent in doc.ents:
        if ent.label_ == 'ORG':
            lower = ent.text.lower()
            # Filter out educational institutions
            if any(skip in lower for skip in ['university', 'college', 'institute', 'school', 'academy']):
                continue
            # Filter out job titles that NER incorrectly labels as ORG
            title_keywords = ['intern', 'engineer', 'developer', 'analyst', 'manager', 'scientist', 
                            'researcher', 'lead', 'senior', 'junior', 'principal', 'staff', 'head',
                            'director', 'vp', 'vice president', 'architect', 'consultant']
            if any(kw in lower for kw in title_keywords):
                continue
            if not _is_non_company(ent.text):
                words = lower.split()
                if not any(w in SECTION_HEADER_WORDS for w in words):
                    return ent.text.strip()
    
    # FOURTH: Heuristic - look for lines with company suffixes
    lines = text.split('\n')
    for line in lines:
        line_lower = line.lower().strip()
        if any(suffix in line_lower for suffix in COMPANY_SUFFIXES):
            words = line_lower.split()
            if not any(w in SECTION_HEADER_WORDS for w in words):
                if not _is_non_company(line):
                    return line.strip()
    
    return None


def _extract_title_from_text(text: str, nlp) -> Optional[str]:
    """Extract job title from text."""
    # Common job title patterns
    title_patterns = [
        r'\b(?:Senior|Junior|Lead|Principal|Staff|Head\s+of|Director|VP|Vice\s+President)\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b',
        r'\b(?:Software|Data|ML|AI|DevOps|Cloud|Backend|Frontend|Full\s+Stack|Mobile|Web)\s+(?:Engineer|Developer|Scientist|Analyst|Architect)\b',
        r'\b(?:Project|Product|Program|Engineering)\s+Manager\b',
        r'\b(?:QA|Test|Automation)\s+(?:Engineer|Analyst|Lead)\b',
        r'\b(?:System|Network|Database|Security)\s+(?:Administrator|Engineer|Analyst)\b',
        r'\b(?:AI|ML|Machine\s+Learning)\s+(?:Engineer|Intern|Researcher|Scientist)\b',
        r'\b(?:Data\s+(?:Scientist|Analyst|Engineer))\b',
        r'\b(?:Research\s+(?:Intern|Assistant|Scientist))\b',
        r'\b(?:Intern|Trainee|Apprentice)\b',
    ]
    
    for pat in title_patterns:
        match = re.search(pat, text, re.IGNORECASE)
        if match:
            return match.group(0).strip()
    
    # Try NER for PERSON/ORG combinations that might indicate title
    if nlp:
        doc = nlp(text)
        for ent in doc.ents:
            if ent.label_ in ('ORG', 'PERSON') and len(ent.text.split()) <= 4:
                # Could be a title if it's short and capitalized
                if ent.text.istitle() and not _is_non_company(ent.text):
                    return ent.text.strip()
    
    return None


def _parse_date_range(date_str: str) -> tuple[Optional[str], Optional[str], Optional[float]]:
    """Parse a date range string into start, end, and duration in years."""
    date_str = date_str.strip()
    parts = re.split(r'\s*[-–—]\s*', date_str)
    
    if len(parts) != 2:
        return None, None, None
    
    start_date = parts[0].strip()
    end_date = parts[1].strip()
    
    # Calculate duration with month precision
    duration_years = None
    try:
        # Try to parse month and year
        month_map = {
            'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
            'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12
        }
        
        start_month = None
        start_year = None
        end_month = None
        end_year = None
        
        # Parse start date
        start_match = re.search(r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{4})', start_date, re.IGNORECASE)
        if start_match:
            start_month = month_map[start_match.group(1).lower()[:3]]
            start_year = int(start_match.group(2))
        else:
            # Try year only
            year_match = re.search(r'\b(19|20)\d{2}\b', start_date)
            if year_match:
                start_year = int(year_match.group())
                start_month = 1
        
        # Parse end date
        end_match = re.search(r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{4})', end_date, re.IGNORECASE)
        if end_match:
            end_month = month_map[end_match.group(1).lower()[:3]]
            end_year = int(end_match.group(2))
        elif end_date.lower() in ('present', 'current', 'now', 'till date'):
            now = datetime.now()
            end_year = now.year
            end_month = now.month
        else:
            year_match = re.search(r'\b(19|20)\d{2}\b', end_date)
            if year_match:
                end_year = int(year_match.group())
                end_month = 12
        
        if start_year and end_year and start_month and end_month:
            total_months = (end_year - start_year) * 12 + (end_month - start_month)
            duration_years = round(total_months / 12.0, 1)
        elif start_year and end_year:
            duration_years = round(end_year - start_year + 0.5, 1)
    except Exception:
        pass
    
    return start_date, end_date, duration_years


def _find_date_ranges_in_elements(elements: List[ParsedElement]) -> List[tuple[int, str, str, float]]:
    """Find date ranges in elements and return (element_index, start, end, duration)."""
    date_ranges = []
    for idx, elem in enumerate(elements):
        matches = list(re.finditer(DATE_RANGE_PATTERN, elem.text, re.IGNORECASE))
        for match in matches:
            start, end, dur = _parse_date_range(match.group(0))
            if start and dur is not None:
                date_ranges.append((idx, start, end, dur))
    return date_ranges


def extract_experience_from_sections(sections: List[Section]) -> Dict[str, Any]:
    """
    Extract structured experience from detected sections.
    
    Uses Nemotron Parse's section detection and element ordering
    to correctly associate bullets with experience entries.
    """
    nlp = get_nlp()
    details = []
    
    # Find experience section
    exp_section = None
    for section in sections:
        if section.name == 'experience':
            exp_section = section
            break
    
    if not exp_section:
        # Fallback: search all sections for experience-like content
        for section in sections:
            text = _extract_section_text(section)
            if re.search(DATE_RANGE_PATTERN, text, re.IGNORECASE):
                exp_section = section
                break
    
    if not exp_section:
        return {
            'total_years': None,
            'level': 'unknown',
            'raw_matches': [],
            'details': []
        }
    
    elements = exp_section.elements
    date_ranges = _find_date_ranges_in_elements(elements)
    
    # Group elements by date ranges (each date range = one experience entry)
    for i, (elem_idx, start_date, end_date, duration_years) in enumerate(date_ranges):
        # Get the experience entry elements
        # Start from the date range element, go backwards to find title/company
        # Go forwards to collect bullets
        
        entry_elements = []
        
        # Look backwards for title/company (max 3 elements before date)
        for j in range(max(0, elem_idx - 3), elem_idx):
            entry_elements.append(elements[j])
        
        # Include the date element
        entry_elements.append(elements[elem_idx])
        
        # Look forwards for bullets/description (until next date range or section end)
        next_date_idx = date_ranges[i + 1][0] if i + 1 < len(date_ranges) else len(elements)
        for j in range(elem_idx + 1, next_date_idx):
            # Stop if we hit another section header
            if elements[j].semantic_class.lower() == 'section-header':
                break
            entry_elements.append(elements[j])
        
        # Combine text
        entry_text = '\n'.join(e.text for e in entry_elements)
        
        # Extract company
        company = _extract_company_from_text(entry_text, nlp)
        
        # Extract title - look at elements before the date
        title = None
        for e in entry_elements[:-1]:  # Exclude date element
            t = _extract_title_from_text(e.text, nlp)
            if t:
                title = t
                break
        
        # If still no title, try the first line before date
        if not title:
            for e in reversed(entry_elements[:-1]):
                first_line = e.text.split('\n')[0].strip()
                if (len(first_line) < 80 and 
                    not re.search(r'\b(?:and|or|with|in|at|the|a|an|designed|built|developed|improved)\b', first_line.lower()) and
                    not _is_non_company(first_line)):
                    title = first_line
                    break
        
        # Build description from bullet points
        description_parts = []
        for e in entry_elements:
            text = e.text.strip()
            # Skip if it's the date, company, or title
            if text == elements[elem_idx].text.strip():
                continue
            if company and text == company:
                continue
            if title and text == title:
                continue
            # Skip section headers
            if e.semantic_class.lower() == 'section-header':
                continue
            # Skip if it's a known non-company word
            if _is_non_company(text):
                continue
            description_parts.append(text)
        
        description = ' '.join(description_parts)
        description = re.sub(r'\s+', ' ', description).strip()
        
        if company or title or duration_years:
            details.append({
                'company': company,
                'title': title,
                'duration': f"{start_date} - {end_date}",
                'start_date': start_date,
                'end_date': end_date,
                'duration_years': duration_years,
                'description': description[:500] if description else None
            })
    
    # Calculate total years
    all_years = [d['duration_years'] for d in details if d['duration_years']]
    detail_total = sum(all_years) if all_years else 0
    
    # Also check for explicit total years mentions
    full_text = _extract_section_text(exp_section)
    patterns = [
        r'(\d+)\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:experience|exp)',
        r'(\d+)\+?\s*(?:years?|yrs?)\s+(?:in|at|with|of)',
        r'experience\s+of\s+(\d+)\+?\s*(?:years?|yrs?)',
        r'over\s+(\d+)\s+(?:years?|yrs?)',
    ]
    nums = []
    for pat in patterns:
        for m in re.finditer(pat, full_text.lower()):
            try: nums.append(int(m.group(1)))
            except (IndexError, ValueError): pass
    
    explicit_total = max(nums) if nums else None
    
    if detail_total > 0:
        total = max(explicit_total or 0, detail_total)
    else:
        total = explicit_total
    
    # Determine level
    tl = full_text.lower()
    if any(kw in tl for kw in ['fresher', 'fresh graduate', '0 years', 'entry level', 'no experience']):
        level = 'fresher'
    elif total is not None:
        level = 'junior' if total <= 2 else ('mid' if total <= 5 else 'senior')
    elif any(kw in tl for kw in ['senior', 'lead', 'principal', 'staff', 'head of']):
        level = 'senior'
    elif any(kw in tl for kw in ['junior', 'associate', 'intern', 'trainee']):
        level = 'junior'
    else:
        level = 'unknown'
    
    return {
        'total_years': round(total, 1) if total else None,
        'level': level,
        'raw_matches': [],
        'details': details
    }


def extract_education_from_sections(sections: List[Section]) -> List[Dict[str, Any]]:
    """Extract education from detected sections."""
    nlp = get_nlp()
    results = []
    
    # Find education section
    edu_section = None
    for section in sections:
        if section.name == 'education':
            edu_section = section
            break
    
    if not edu_section:
        return []
    
    text = _extract_section_text(edu_section)
    
    # Degree patterns
    degree_patterns = [
        r'\b(?:B\.?Tech|B\.?E\.?|B\.?Sc|B\.?Com|B\.?A\.?|Bachelor(?:\'s)?|B\.S\.?)\.?\s*(?:in|of)?\s*([A-Za-z\s&]+)',
        r'\b(?:M\.?Tech|M\.?E\.?|M\.?Sc|M\.?Com|M\.?A\.?|M\.?B\.?A\.?|Master(?:\'s)?|M\.S\.?)\.?\s*(?:in|of)?\s*([A-Za-z\s&]+)',
        r'\b(?:Ph\.?D\.?|Doctorate)\.?\s*(?:in|of)?\s*([A-Za-z\s&]+)',
        r'\b(?:Diploma|Associate\s+Degree)\.?\s*(?:in|of)?\s*([A-Za-z\s&]+)',
    ]
    
    inst_patterns = [
        r'\b(?:University|Institute|College|IIT|NIT|BITS|MIT|Stanford|Harvard|Berkeley|CMU|Georgia\s+Tech)\b[^,\n]*',
    ]
    
    year_pattern = r'\b(19|20)\d{2}\b'
    
    # Split by lines
    lines = text.split('\n')
    current_entry = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if any(re.search(h, line.lower()) for h in SECTION_KEYWORDS['education']):
            continue
        current_entry.append(line)
    
    # Process entries
    entries = re.split(r'\n\s*\n', '\n'.join(current_entry))
    
    for entry in entries:
        entry = entry.strip()
        if len(entry) < 10:
            continue
            
        degree = None
        institution = None
        year = None
        
        for pat in degree_patterns:
            match = re.search(pat, entry, re.IGNORECASE)
            if match:
                degree = match.group(0).strip()
                break
        
        for pat in inst_patterns:
            match = re.search(pat, entry, re.IGNORECASE)
            if match:
                institution = match.group(0).strip()
                break
        
        if not institution and nlp:
            doc = nlp(entry)
            for ent in doc.ents:
                if ent.label_ == 'ORG':
                    lower = ent.text.lower()
                    if any(edu_kw in lower for edu_kw in ['university', 'college', 'institute', 'iit', 'nit', 'bits', 'school']):
                        institution = ent.text.strip()
                        break
        
        year_matches = list(re.finditer(year_pattern, entry))
        if year_matches:
            year = int(year_matches[-1].group())
        
        if degree or institution:
            results.append({
                'degree': degree,
                'institution': institution,
                'year': year,
                'raw_text': entry[:200]
            })
    
    return results[:5] if results else []


def extract_name_from_header_section(sections: List[Section], full_text: str) -> str:
    """Extract name from header section or top of document."""
    nlp = get_nlp()
    
    # First try header section
    header_section = None
    for section in sections:
        if section.name == 'header':
            header_section = section
            break
    
    search_text = ''
    if header_section:
        search_text = _extract_section_text(header_section)
    else:
        # Use first 1500 chars of full text
        search_text = full_text[:1500]
    
    # Try to extract name from contact line (first line usually)
    lines = search_text.split('\n')
    if lines:
        first_line = lines[0].strip()
        # Name is typically the first part before separators
        # e.g., "VANSH DHULE📍Pune, Maharashtra | 📞 +91 9970340792| ✉️ vanshdhule03@gmail.com"
        name_part = first_line.split('📍')[0].split('|')[0].split('📞')[0].split('✉️')[0].split('🔗')[0].strip()
        if name_part and len(name_part.split()) >= 2 and not _is_non_company(name_part):
            # Validate with NER if available
            if nlp:
                for ent in nlp(name_part).ents:
                    if ent.label_ == 'PERSON':
                        return ent.text.strip()
            # Fallback: use the name part if it looks like a name
            if all(w[0].isupper() for w in name_part.split() if w):
                return name_part
    
    if nlp:
        for ent in nlp(search_text).ents:
            if ent.label_ == 'PERSON':
                name = ent.text.strip()
                # Filter out common false positives
                if not _is_non_company(name) and len(name.split()) >= 2:
                    return name
    
    return 'N/A'


def extract_email_from_text(text: str) -> str:
    import re
    m = re.search(r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b', text)
    return m.group(0) if m else 'N/A'


def extract_phone_from_text(text: str) -> str:
    import re
    m = re.search(r'(\+?\d[\d\s\-().]{7,}\d)', text)
    return m.group(0).strip() if m else 'N/A'


def extract_location_from_text(text: str, sections: Optional[List[Section]] = None) -> Optional[str]:
    nlp = get_nlp()
    if not nlp:
        return None
    
    # First try header section for location
    if sections:
        header_section = None
        for section in sections:
            if section.name == 'header':
                header_section = section
                break
        
        if header_section:
            header_text = _extract_section_text(header_section)
            # Look for location patterns in header
            location_patterns = [
                r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*),\s*([A-Z]{2}|[A-Z][a-z]+)\b',  # City, State
                r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*),\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b',  # City, Country
                r'📍\s*([^|📞✉️🔗]+)',  # Emoji marker
            ]
            for pat in location_patterns:
                matches = re.findall(pat, header_text)
                for match in matches:
                    if isinstance(match, tuple):
                        loc = ', '.join(match)
                    else:
                        loc = match
                    loc = loc.strip()
                    if loc and not _is_non_company(loc):
                        return loc
            
            # Also try NER on header
            doc = nlp(header_text[:500])
            for ent in doc.ents:
                if ent.label_ in ('GPE', 'LOC'):
                    loc = ent.text.strip()
                    if not _is_non_company(loc):
                        return loc
    
    # Fallback: NER on first 2000 chars of full text
    doc = nlp(text[:2000])
    locations = []
    for ent in doc.ents:
        if ent.label_ in ('GPE', 'LOC'):
            loc = ent.text.strip()
            if not _is_non_company(loc):
                locations.append(loc)
    
    if locations:
        for loc in locations:
            if ',' in loc:
                return loc
        return locations[0]
    return None


def extract_all_features_enhanced(text: str, raw_text: Optional[str] = None, nemotron_result: Optional[NemotronParseResult] = None) -> Dict[str, Any]:
    """
    Enhanced feature extraction using Nemotron Parse structure.
    
    If nemotron_result is provided, uses its section detection and element ordering.
    Otherwise falls back to text-only parsing.
    
    Args:
        text: Cleaned resume text
        raw_text: Raw resume text (before cleaning) for contact info extraction
        nemotron_result: Parsed document structure from Nemotron Parse
    """
    if raw_text is None:
        raw_text = text
    
    sections = None
    if nemotron_result and nemotron_result.pages:
        # Use Nemotron Parse structure
        sections = _detect_sections(nemotron_result.pages)
        
        experience = extract_experience_from_sections(sections)
        education = extract_education_from_sections(sections)
        name = extract_name_from_header_section(sections, raw_text)
    else:
        # Fallback to original text-based extraction
        from nlp.extractor import (
            extract_name, extract_email, extract_phone,
            extract_education, extract_experience, extract_location
        )
        experience = extract_experience(text)
        education = extract_education(text)
        name = extract_name(raw_text)
    
    # Extract contact info from RAW text (before cleaning removes it)
    email = extract_email_from_text(raw_text)
    phone = extract_phone_from_text(raw_text)
    location = extract_location_from_text(raw_text, sections)
    skills = find_skills(text)
    
    return {
        'name': name,
        'email': email,
        'phone': phone,
        'skills': skills,
        'education': education,
        'experience': experience,
        'location': location,
        'full_text': text,
        'parser_used': nemotron_result.parser_used if nemotron_result else 'text_only'
    }


def parse_and_extract(pdf_path: str, use_nemotron: bool = True) -> Dict[str, Any]:
    """
    Full pipeline: parse document with Nemotron Parse 2.0, then extract features.
    
    Returns extracted features with parser metadata.
    """
    from scripts.parse_pdf import extract_text_from_pdf
    from scripts.clean_text import clean_resume_text
    from scripts.parse_docx import extract_text_from_docx
    
    # Get raw text for fallback and skill matching
    raw_text = extract_text_from_pdf(pdf_path)
    if raw_text.startswith("Error"):
        # Try DOCX
        raw_text = extract_text_from_docx(pdf_path)
    
    cleaned = clean_resume_text(raw_text)
    
    # Parse with Nemotron
    nemotron_result = parse_document(pdf_path, use_nemotron)
    
    # Extract features using enhanced parser
    features = extract_all_features_enhanced(cleaned, raw_text, nemotron_result)
    
    # Add parser metadata
    features['parser_metadata'] = {
        'parser_used': nemotron_result.parser_used,
        'parse_time_ms': nemotron_result.parse_time_ms,
        'pages_parsed': len(nemotron_result.pages)
    }
    
    return features


if __name__ == '__main__':
    import sys
    import json
    logging.basicConfig(level=logging.INFO)
    
    path = sys.argv[1] if len(sys.argv) > 1 else '../uploads/VOIS_Resume.docx'
    # Convert DOCX to PDF first for testing, or use text directly
    
    # For now, test with the text we already have
    from scripts.parse_docx import extract_text_from_docx
    from scripts.clean_text import clean_resume_text
    from nlp.nemotron_parse import _parse_with_local_fallback
    
    raw = extract_text_from_docx(path)
    cleaned = clean_resume_text(raw)
    nemotron_result = _parse_with_local_fallback(path)  # Uses local fallback for DOCX
    features = extract_all_features_enhanced(cleaned, raw, nemotron_result)
    
    with open('test_enhanced_output.json', 'w', encoding='utf-8') as f:
        json.dump(features, f, indent=2, default=str)
    print('Enhanced extraction complete. Check test_enhanced_output.json')