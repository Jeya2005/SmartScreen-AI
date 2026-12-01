# nlp/spacy_loader.py
"""
Shared spaCy model loader - singleton pattern to prevent double loading.
"""
import logging
import spacy

logger = logging.getLogger(__name__)

_nlp = None
_model_name = "en_core_web_sm"


def get_nlp(model_name: str = None) -> spacy.Language | None:
    """
    Get or load the spaCy NLP model (singleton).
    
    Args:
        model_name: Optional model name to load. Defaults to 'en_core_web_sm'.
                    Once loaded, subsequent calls with different model_name are ignored.
    
    Returns:
        spaCy Language model or None if loading failed.
    """
    global _nlp, _model_name
    
    if model_name:
        _model_name = model_name
    
    if _nlp is None:
        try:
            _nlp = spacy.load(_model_name)
            logger.info("Loaded spaCy model: %s", _model_name)
        except OSError:
            logger.warning(
                "spaCy '%s' not found. Run: python -m spacy download %s",
                _model_name, _model_name
            )
            _nlp = None
    
    return _nlp


def reset_nlp():
    """Reset the cached NLP model (useful for testing)."""
    global _nlp
    _nlp = None


# For backwards compatibility
get_spacy = get_nlp