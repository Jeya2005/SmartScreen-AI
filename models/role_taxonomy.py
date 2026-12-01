"""Single source of truth for SmartScreen AI's technical-role taxonomy.

Version 2 is the product-intended 34-role taxonomy from the canonical training
pipeline. Only roles with actual training support are expected to appear in a
particular fitted encoder. Roles with zero/insufficient records stay in the
contract but are NOT represented as validated model outputs.
"""
from __future__ import annotations

import math
import re
import unicodedata
from typing import Optional

TAXONOMY_VERSION = "smartscreen_role_taxonomy_v2"

# ---------------------------------------------------------------------------
# Canonical role taxonomy
# ---------------------------------------------------------------------------
# These are the model's output classes. Alias variants and seniority levels
# normalize to one canonical class. In particular, ML/NLP/Computer Vision roles
# map to AI Engineer, while MLOps Engineer remains its own class.
# 
# The following 34 roles constitute the V2 canonical taxonomy.
# Three roles (Software Engineer, Robotics Engineer, IoT Engineer) are retained
# despite having zero eligible training examples, to preserve the intended
# taxonomy scope. The following 18 roles were removed due to zero eligible
# examples and no near-term data acquisition path:
# Database Administrator, Cybersecurity Analyst, Security Engineer,
# Penetration Tester, SOC Analyst, Cloud Security Engineer, Hadoop Developer,
# Big Data Engineer, Data Warehouse Engineer, Blockchain Developer,
# AR/VR Developer, Quantum Computing Engineer, Salesforce Developer,
# System Analyst, Technical Product Manager, Scrum Master / Agile Coach,
# Hardware Engineer, VLSI Engineer.
CANONICAL_ROLES = [
    "Software Engineer",
    "Software Engineer - Frontend",
    "Software Engineer - Backend",
    "Software Engineer - Full Stack",
    "Mobile App Developer",
    "Java Developer",
    "Python Developer",
    ".NET Developer",
    "Web Developer",
    "Game Developer",
    "Embedded Systems Engineer",
    "QA Engineer",
    "Automation Testing Engineer",
    "Data Scientist",
    "Data Analyst",
    "Data Engineer",
    "AI Engineer",
    "MLOps Engineer",
    "BI Analyst / Developer",
    "Research Scientist (AI/ML)",
    "DevOps Engineer",
    "Cloud Engineer",
    "Site Reliability Engineer",
    "Systems Administrator",
    "Network Engineer",
    "Network Security Engineer",
    "Platform Engineer",
    "ETL Developer",
    "IoT Engineer",
    "Robotics Engineer",
    "SAP Developer / Consultant",
    "Project Manager / PMO",
    "Technical Business Analyst",
    "Electrical Engineer",
]

SENIORITY_TOKENS = {
    "junior", "jr", "senior", "sr", "lead", "principal", "staff",
    "associate", "intern", "internship", "graduate", "entry", "mid",
    "intermediate", "experienced", "i", "ii", "iii", "iv",
}


def _role_key(value: object) -> str:
    """Normalize a title for exact alias matching; do not inspect resume text."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return ""
    text = unicodedata.normalize("NFKC", str(value)).strip().lower()
    if not text or text in {"nan", "none", "null", "unknown", "n/a", "na"}:
        return ""

    # Protect language/platform names before punctuation normalization.
    text = text.replace("asp.net", " aspnet ")
    text = text.replace(".net", " dotnet ")
    text = re.sub(r"\bdot\s*net\b", " dotnet ", text)
    text = text.replace("c++", " cpp ").replace("c#", " csharp ")
    text = text.replace("node.js", " nodejs ").replace("vue.js", " vuejs ")
    text = text.replace("react.js", " reactjs ")
    text = text.replace("&", " and ")
    text = re.sub(r"\bfront\s*end\b", " frontend ", text)
    text = re.sub(r"\bback\s*end\b", " backend ", text)
    text = re.sub(r"\bfull\s*stack\b", " full stack ", text)
    text = re.sub(r"\bai\s*/\s*ml\b", " ai ml ", text)
    text = re.sub(r"\bml\s*/\s*ops\b", " mlops ", text)
    text = re.sub(r"\bci\s*/\s*cd\b", " cicd ", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    tokens = text.split()

    # Remove seniority/level markers only at title boundaries. This makes
    # Junior/Senior Java Developer equivalent to Java Developer without
    # deleting words in the middle of a role name.
    while tokens and tokens[0] in SENIORITY_TOKENS:
        tokens.pop(0)
    while tokens and tokens[-1] in SENIORITY_TOKENS:
        tokens.pop()
    if tokens and tokens[-1].isdigit() and tokens[-1] in {"1", "2", "3", "4"}:
        tokens.pop()
    return " ".join(tokens)


# Explicit title aliases. Keep this title-only: never map a label by finding a
# keyword somewhere in a resume. Context-sensitive, generic tech-adjacent roles
# are handled separately below.
_ALIAS_GROUPS = {
    "Software Engineer": [
        "software engineer", "software developer", "software development engineer",
        "software programmer", "application developer", "application engineer",
    ],
    "Software Engineer - Frontend": [
        "frontend developer", "frontend engineer", "frontend software engineer",
        "ui developer", "front end software developer", "react developer",
        "angular developer", "web ui developer",
    ],
    "Software Engineer - Backend": [
        "backend developer", "backend engineer", "backend software engineer",
        "server side developer", "api developer", "node js developer", "nodejs developer",
    ],
    "Software Engineer - Full Stack": [
        "full stack developer", "full stack engineer", "full stack software engineer",
        "fullstack developer", "fullstack engineer",
    ],
    "Mobile App Developer": [
        "mobile app developer", "mobile developer", "android developer", "ios developer",
        "flutter developer", "react native developer", "mobile application developer",
    ],
    "Java Developer": ["java developer", "java programmer", "java software developer"],
    "Python Developer": ["python developer", "python programmer", "python software developer"],
    ".NET Developer": ["dotnet developer", "dotnet engineer", "aspnet developer", ".net developer", "csharp developer"],
    "Web Developer": ["web developer", "web designer", "web designing", "web designer developer", "website developer"],
    "Game Developer": ["game developer", "game programmer", "gameplay programmer", "game engineer"],
    "Embedded Systems Engineer": ["embedded systems engineer", "embedded engineer", "firmware engineer", "embedded software engineer"],
    "QA Engineer": [
        "qa engineer", "quality assurance engineer", "software tester", "software test engineer",
        "manual tester", "testing", "test engineer", "quality analyst",
    ],
    "Automation Testing Engineer": [
        "automation testing engineer", "automation testing", "test automation engineer", "automation tester",
        "qa automation engineer", "automation qa engineer", "automated test engineer",
    ],
    "Data Scientist": ["data scientist", "data science", "data science specialist"],
    "Data Analyst": ["data analyst", "data analytics analyst", "analytics analyst"],
    "Data Engineer": ["data engineer", "data engineering developer"],
    "AI Engineer": [
        "ai engineer", "artificial intelligence engineer", "ai ml engineer", "ai ml developer",
        "ai ml specialist", "ml engineer", "machine learning engineer", "machine learning developer", "machine learning specialist", "ml developer",
        "nlp engineer", "nlp developer", "natural language processing engineer", "computer vision engineer",
        "computer vision developer", "computer vision specialist", "cv engineer", "genai engineer", "genai developer", "gen ai engineer",
        "generative ai engineer", "generative ai developer", "llm engineer", "llm developer", "large language model engineer",
        "rag engineer", "rag developer", "retrieval augmented generation engineer", "applied ai engineer",
        "applied machine learning engineer", "deep learning engineer", "ai application engineer",
    ],
    "MLOps Engineer": [
        "mlops engineer", "ml ops engineer", "machine learning operations engineer",
        "machine learning platform operations engineer",
    ],
    "BI Analyst / Developer": [
        "bi analyst", "bi developer", "business intelligence analyst", "business intelligence developer",
        "power bi developer", "tableau developer", "business intelligence specialist",
    ],
    "Research Scientist (AI/ML)": [
        "research scientist ai ml", "ai research scientist", "machine learning research scientist",
        "research scientist artificial intelligence", "research scientist machine learning",
    ],
    "DevOps Engineer": ["devops engineer", "dev ops engineer", "devops specialist", "build and release engineer"],
    "Cloud Engineer": ["cloud engineer", "cloud infrastructure engineer", "cloud platform engineer", "cloud operations engineer"],
    "Site Reliability Engineer": ["site reliability engineer", "sre", "site reliability specialist"],
    "Systems Administrator": ["systems administrator", "system administrator", "sysadmin", "system admin", "linux administrator", "windows administrator"],
    "Network Engineer": ["network engineer", "network administrator", "network operations engineer"],
    "Platform Engineer": ["platform engineer", "developer platform engineer", "internal platform engineer"],
    "Database Administrator": ["database administrator", "database admin", "dba", "sql database administrator", "database operations administrator"],
    "Cybersecurity Analyst": ["cybersecurity analyst", "cyber security analyst", "information security analyst", "infosec analyst"],
    "Security Engineer": ["security engineer", "cybersecurity engineer", "cyber security engineer", "information security engineer"],
    "Network Security Engineer": ["network security engineer", "network security specialist"],
    "ETL Developer": ["etl developer", "etl engineer", "extract transform load developer"],
    "IoT Engineer": ["iot engineer", "internet of things engineer", "iot developer", "embedded iot engineer"],
    "Robotics Engineer": ["robotics engineer", "robotics developer", "robotics software engineer"],
    "SAP Developer / Consultant": ["sap developer", "sap consultant", "sap abap developer", "sap technical consultant", "sap engineer"],
    "Project Manager / PMO": ["technical project manager", "it project manager", "software project manager", "project manager pmo", "pmo analyst", "project management officer"],
    "Technical Business Analyst": ["technical business analyst", "it business analyst", "business systems analyst", "technical systems business analyst"],
    "Electrical Engineer": ["electrical engineer", "electrical systems engineer", "electronics engineer"],
}

ROLE_ALIASES: dict[str, str] = {}
for _canonical, _aliases in _ALIAS_GROUPS.items():
    for _alias in [_canonical, *_aliases]:
        ROLE_ALIASES[_role_key(_alias)] = _canonical

# Titles that are ambiguous without evidence in the resume text. These are not
# automatically mapped just because a generic label appears in a dataset.
_CONTEXTUAL_LABELS = {
    "business analyst": "Technical Business Analyst",
    "project manager": "Project Manager / PMO",
    "pmo": "Project Manager / PMO",
    "electrical engineering": "Electrical Engineer",
    "electrical engineer": "Electrical Engineer",
}

_TECH_EVIDENCE = re.compile(
    r"\b(?:python|java|javascript|typescript|c\+\+|c#|\.net|sql|nosql|aws|azure|gcp|"
    r"docker|kubernetes|terraform|react|angular|node\.js|pytorch|tensorflow|scikit.learn|"
    r"spark|hadoop|etl|api|microservices|ci/cd|linux|cybersecurity|network security|"
    r"salesforce|sap|firmware|embedded|fpga|vlsi|pcb|plc|iot|devops|cloud|data pipeline|"
    r"machine learning|artificial intelligence|database|power bi|tableau|agile|scrum|"
    r"software development|software engineering|platform engineering|sre|site reliability)\b",
    re.IGNORECASE,
)


def canonicalize_role(raw_label: object, resume_text: object = "") -> Optional[str]:
    """Return a canonical role, or None for unknown/out-of-scope labels.

    ML Engineer, NLP Engineer and Computer Vision Engineer map to AI Engineer.
    MLOps Engineer is checked first and remains a separate output class.
    """
    key = _role_key(raw_label)
    if not key:
        return None

    # Specific class precedence is encoded in the exact alias table. MLOps and
    # AI research roles have dedicated canonical classes above.
    if key in ROLE_ALIASES:
        canonical = ROLE_ALIASES[key]
        # A legacy alias group can remain in the mapping for migration diagnostics,
        # but a label removed from the active product taxonomy must never enter training.
        if canonical not in CANONICAL_ROLES:
            return None
        if canonical in {"Electrical Engineer", "Technical Business Analyst", "Project Manager / PMO"}:
            text = "" if resume_text is None else str(resume_text)
            if not _TECH_EVIDENCE.search(text) and key not in {
                _role_key("technical business analyst"), _role_key("it business analyst"),
                _role_key("business systems analyst"), _role_key("technical project manager"),
                _role_key("it project manager"), _role_key("software project manager"),
            }:
                return None
        return canonical

    if key in _CONTEXTUAL_LABELS:
        text = "" if resume_text is None else str(resume_text)
        contextual_target = _CONTEXTUAL_LABELS[key]
        if contextual_target not in CANONICAL_ROLES:
            return None
        if _TECH_EVIDENCE.search(text):
            return contextual_target
        return None

    # Generic or non-technical categories such as Accountant, Advocate, HR,
    # Information Technology, Database, Intern, Developer and Analyst are not
    # forced into a nearby class.
    return None


def get_category_mapping() -> dict[str, str]:
    """Return only aliases whose destination is part of the active v2 taxonomy."""
    return {alias: target for alias, target in ROLE_ALIASES.items() if target in CANONICAL_ROLES}




def taxonomy_contract() -> dict:
    return {
        "taxonomy_version": TAXONOMY_VERSION,
        "canonical_roles": list(CANONICAL_ROLES),
        "canonical_role_count": len(CANONICAL_ROLES),
        "aliases": get_category_mapping(),
        "policy": {
            "title_only_alias_matching": True,
            "contextual_labels_require_technical_resume_evidence": True,
            "out_of_scope_or_removed_labels_return_none": True,
            "unrepresented_classes_are_not_claimed_as_validated": True,
        },
    }


LEGACY_V1_CLASSES = [
    "AI/ML Engineer", "Blockchain Developer", "Business Analyst", "Cloud Engineer",
    "Cybersecurity Engineer", "Data Analyst", "Data Architect", "Data Engineer",
    "Data Scientist", "Database Engineer", "DevOps Engineer", "ERP/CRM Developer",
    "Embedded Engineer", "Engineering Manager", "Game Developer", "Mobile Developer",
    "Network Engineer", "Product Manager", "Project Manager", "QA/Automation Engineer",
    "Robotics Engineer", "Sales Engineer", "Software Architect",
    "Software Engineer - Backend", "Software Engineer - Frontend",
    "Software Engineer - Full Stack", "System Administrator", "Technical Writer", "UI/UX Designer",
]


def migrate_legacy_label(label: str, resume_text: str = "") -> dict:
    """Explicit v1->v2 mapping. Unmapped labels abstain; no nearest-class guessing."""
    key = _role_key(label)
    contextual = {
        "business analyst": "Technical Business Analyst",
        "project manager": "Project Manager / PMO",
    }
    if key in contextual:
        target = contextual[key]
        resolved = canonicalize_role(label, resume_text)
        return {
            "legacy_label": label,
            "target_role": resolved,
            "status": "MAPPED_WITH_RESUME_EVIDENCE" if resolved else "CONTEXT_REQUIRED_OR_UNSUPPORTED",
            "reason": "This broad legacy title maps only when technical evidence is present in the resume.",
        }
    target = canonicalize_role(label, resume_text)
    if target:
        return {"legacy_label": label, "target_role": target, "status": "MAPPED_EXPLICIT_ALIAS", "reason": "Explicit canonical title alias."}
    return {
        "legacy_label": label,
        "target_role": None,
        "status": "UNMAPPED_ABSTAIN",
        "reason": "No safe one-to-one v2 equivalent exists; do not force this class into a nearby role.",
    }


def legacy_taxonomy_migration() -> dict:
    return {
        "from_taxonomy_version": "1.0",
        "to_taxonomy_version": TAXONOMY_VERSION,
        "legacy_classes": {label: migrate_legacy_label(label) for label in LEGACY_V1_CLASSES},
        "policy": "No nearest-class guessing. Contextual labels require resume evidence; other unmapped legacy classes abstain.",
    }
