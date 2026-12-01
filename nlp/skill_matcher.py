# nlp/skill_matcher.py
"""
Config-driven skill matching.
Loads SKILL_ONTOLOGY from configs/model_config.yaml.
Falls back to a minimal hardcoded set if the config file is missing.
To add skills: edit configs/model_config.yaml — no code change needed.
"""
import logging
from pathlib import Path
import yaml
from spacy.matcher import PhraseMatcher

from nlp.spacy_loader import get_nlp

logger = logging.getLogger(__name__)

# --- Load ontology from YAML (or fallback) ---
_FALLBACK_ONTOLOGY = {
    'PROGRAMMING':    ['python','java','c++','javascript','typescript','go','ruby','php','kotlin','rust'],
    'WEB_FRAMEWORKS': ['react','angular','vue','django','flask','fastapi','spring','node.js','express.js'],
    'DATABASES':      ['sql','mysql','postgresql','mongodb','redis','cassandra','sqlite','elasticsearch'],
    'CLOUD_DEVOPS':   ['aws','azure','gcp','docker','kubernetes','terraform','ci/cd','github actions'],
    'MACHINE_LEARNING':['machine learning','deep learning','tensorflow','pytorch','scikit-learn',
                        'nlp','pandas','numpy','hugging face','llm','rag','langchain','openai'],
    'DATA_ENGINEERING':['spark','kafka','airflow','dbt','snowflake','bigquery','databricks','etl'],
    'TOOLS_PRACTICES': ['git','github','jira','agile','scrum','rest api','microservices','pytest'],
}

_skill_ontology = None
_skill_matcher = None


def _load_ontology():
    """Lazy-load skill ontology from config."""
    global _skill_ontology
    if _skill_ontology is not None:
        return _skill_ontology

    cfg = Path('configs/model_config.yaml')
    if not cfg.exists():
        logger.warning("configs/model_config.yaml not found — using fallback skill ontology.")
        _skill_ontology = _FALLBACK_ONTOLOGY
        return _skill_ontology
    try:
        with open(cfg) as f:
            data = yaml.safe_load(f)
        ontology = data.get('skill_ontology', {})
        if not ontology:
            logger.warning("skill_ontology empty in config — using fallback.")
            _skill_ontology = _FALLBACK_ONTOLOGY
            return _skill_ontology
        # Normalize: ensure all values are lists of lowercase strings
        _skill_ontology = {cat: [str(s).lower() for s in skills]
                for cat, skills in ontology.items()}
        total_skills = sum(len(v) for v in _skill_ontology.values())
        logger.info("Skill ontology: %d categories, %d skills.", len(_skill_ontology), total_skills)
        return _skill_ontology
    except Exception as exc:
        logger.error("Failed to load skill ontology: %s — using fallback.", exc)
        _skill_ontology = _FALLBACK_ONTOLOGY
        return _skill_ontology


def _get_matcher():
    """Lazy-build PhraseMatcher."""
    global _skill_matcher
    if _skill_matcher is not None:
        return _skill_matcher

    nlp = get_nlp()
    if nlp is None:
        logger.warning("spaCy not available, cannot build skill matcher")
        return None
    ontology = _load_ontology()
    matcher = PhraseMatcher(nlp.vocab, attr='LOWER')
    for category, skills in ontology.items():
        patterns = [nlp.make_doc(skill) for skill in skills]
        matcher.add(category, patterns)
    _skill_matcher = matcher
    return _skill_matcher


def find_skills(text):
    """Returns {category: [skill, ...], ...} found in text."""
    nlp = get_nlp()
    if nlp is None:
        return {}
    matcher = _get_matcher()
    if matcher is None:
        return {}
    doc = nlp(text)
    matches = matcher(doc)
    found = {}
    for match_id, start, end in matches:
        cat = nlp.vocab.strings[match_id]
        skill = doc[start:end].text.lower()
        found.setdefault(cat, set()).add(skill)
    return {cat: sorted(skills) for cat, skills in found.items()}


if __name__ == '__main__':
    sample = """
    Python and Java developer. Built REST APIs with FastAPI and Flask.
    Deployed on AWS using Docker and Kubernetes. Used PostgreSQL and Redis.
    Experience with TensorFlow, PyTorch and LangChain for LLM applications.
    RAG pipeline using ChromaDB and OpenAI. Managed with Jira and Agile.
    """
    import json
    print(json.dumps(find_skills(sample), indent=2))