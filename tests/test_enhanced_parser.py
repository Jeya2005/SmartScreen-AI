# tests/test_enhanced_parser.py
"""
Regression tests for enhanced resume parser with Nemotron Parse 2.0 integration.

Tests the parser against the known problematic resume to ensure:
- Correct name extraction
- Correct contact info extraction
- Correct section detection
- Correct experience extraction (company, title, dates, duration)
- No section leakage (header/summary/projects not in experience)
- Correct duration calculation
"""
import json
import pytest
from scripts.parse_docx import extract_text_from_docx
from scripts.clean_text import clean_resume_text
from nlp.nemotron_parse import _parse_with_local_fallback
from nlp.enhanced_extractor import extract_all_features_enhanced


class TestEnhancedParser:
    """Test enhanced parser with the problematic resume."""
    
    @pytest.fixture
    def resume_features(self):
        """Extract features from the test resume."""
        raw = extract_text_from_docx('uploads/VOIS_Resume.docx')
        cleaned = clean_resume_text(raw)
        nemotron_result = _parse_with_local_fallback('uploads/VOIS_Resume.docx')
        return extract_all_features_enhanced(cleaned, raw, nemotron_result)
    
    def test_name_extraction(self, resume_features):
        """Name should be VANSH DHULE."""
        assert resume_features['name'] == 'VANSH DHULE', f"Expected 'VANSH DHULE', got '{resume_features['name']}'"
    
    def test_email_extraction(self, resume_features):
        """Email should be vanshdhule03@gmail.com."""
        assert resume_features['email'] == 'vanshdhule03@gmail.com'
    
    def test_phone_extraction(self, resume_features):
        """Phone should be +91 9970340792."""
        assert resume_features['phone'] == '+91 9970340792'
    
    def test_location_extraction(self, resume_features):
        """Location should be Pune, Maharashtra."""
        assert resume_features['location'] == 'Pune, Maharashtra'
    
    def test_experience_count(self, resume_features):
        """Should have exactly 1 experience entry."""
        details = resume_features['experience']['details']
        assert len(details) == 1, f"Expected 1 experience, got {len(details)}"
    
    def test_experience_1_company(self, resume_features):
        """Experience 1 company should be Infosys Springboard Internship 6.0."""
        details = resume_features['experience']['details']
        assert details[0]['company'] == 'Infosys Springboard Internship 6.0', \
            f"Expected 'Infosys Springboard Internship 6.0', got '{details[0]['company']}'"
    
    def test_experience_1_title(self, resume_features):
        """Experience 1 title should be AI Intern."""
        details = resume_features['experience']['details']
        assert details[0]['title'] == 'AI Intern'
    
    def test_experience_1_dates(self, resume_features):
        """Experience 1 dates should be Dec 2025 – Feb 2026."""
        details = resume_features['experience']['details']
        assert details[0]['start_date'] == 'Dec 2025'
        assert details[0]['end_date'] == 'Feb 2026'
    
    def test_experience_1_duration(self, resume_features):
        """Experience 1 duration should be ~0.2 years (3 months), not 1.5 years."""
        details = resume_features['experience']['details']
        duration = details[0]['duration_years']
        assert duration is not None
        # Should be around 0.2 years (3 months), not 1.5
        assert duration < 0.5, f"Duration should be ~0.2 years (3 months), got {duration}"
        assert duration > 0.1, f"Duration should be > 0.1 years, got {duration}"
    
    def test_no_header_leakage_in_experience(self, resume_features):
        """Header info (name, LinkedIn, GitHub, location) should NOT appear in experience."""
        details = resume_features['experience']['details']
        exp_text = json.dumps(details).lower()
        
        # These should NOT appear in experience
        forbidden = ['vansh', 'dhule', 'linkedin', 'github', 'pune', 'maharashtra']
        for word in forbidden:
            assert word not in exp_text, f"Header word '{word}' leaked into experience: {exp_text}"
    
    def test_no_summary_leakage_in_experience(self, resume_features):
        """Summary/profile content should NOT appear in experience."""
        details = resume_features['experience']['details']
        exp_text = json.dumps(details).lower()
        
        # Summary keywords should not be in experience
        forbidden = ['motivated', 'detail-oriented', 'computer science', 'seeking internship']
        for word in forbidden:
            assert word not in exp_text, f"Summary word '{word}' leaked into experience"
    
    def test_no_projects_leakage_in_experience(self, resume_features):
        """Projects section content should NOT appear as separate experience entries.
        
        Note: Project names mentioned WITHIN experience bullets (e.g., "SmartDocs AI" 
        as a project done during the internship) are CORRECT and expected.
        This test ensures that the PROJECTS section doesn't create separate 
        experience entries.
        """
        details = resume_features['experience']['details']
        
        # Should have only 1 experience entry (the internship)
        # Not separate entries for each academic project
        assert len(details) == 1, f"Expected 1 experience entry, got {len(details)}"
        
        # The single entry should be the internship, not a project
        assert details[0]['company'] == 'Infosys Springboard Internship 6.0'
        assert details[0]['title'] == 'AI Intern'
    
    def test_no_education_leakage_in_experience(self, resume_features):
        """Education content should NOT appear in experience."""
        details = resume_features['experience']['details']
        exp_text = json.dumps(details).lower()
        
        forbidden = ['b.tech', 'mit adt', 'university', 'coursework', 'data structures', 'algorithms']
        for word in forbidden:
            assert word not in exp_text, f"Education word '{word}' leaked into experience"
    
    def test_education_extraction(self, resume_features):
        """Education should be correctly extracted."""
        edu = resume_features['education']
        assert len(edu) >= 1
        assert edu[0]['degree'] == 'B.Tech'
        assert edu[0]['institution'] == 'MIT ADT University'
        assert edu[0]['year'] == 2027
    
    def test_skills_extraction(self, resume_features):
        """Skills should be correctly extracted."""
        skills = resume_features['skills']
        assert 'python' in skills.get('PROGRAMMING', [])
        assert 'llm' in skills.get('MACHINE_LEARNING', [])
        assert 'rag' in skills.get('MACHINE_LEARNING', [])
        assert 'chromadb' in skills.get('DATABASES', [])
        assert 'tableau' in skills.get('DATA_ENGINEERING', [])
    
    def test_parser_metadata(self, resume_features):
        """Parser metadata should be present when using parse_and_extract."""
        # The metadata is added by parse_and_extract, not extract_all_features_enhanced
        # This test verifies the enhanced extractor works correctly
        assert 'parser_used' in resume_features
        assert resume_features['parser_used'] in ('nemotron', 'local_fallback')


class TestParserFallback:
    """Test that fallback works when Nemotron is unavailable."""
    
    def test_local_fallback_works(self):
        """Local fallback should produce valid output."""
        raw = extract_text_from_docx('uploads/VOIS_Resume.docx')
        cleaned = clean_resume_text(raw)
        nemotron_result = _parse_with_local_fallback('uploads/VOIS_Resume.docx')
        features = extract_all_features_enhanced(cleaned, raw, nemotron_result)
        
        assert features['name'] == 'VANSH DHULE'
        assert features['parser_used'] == 'local_fallback'
        assert len(features['experience']['details']) == 1


if __name__ == '__main__':
    pytest.main([__file__, '-v'])