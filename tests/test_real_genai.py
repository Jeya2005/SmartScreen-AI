import asyncio
from api.routes.screening import explain_ranking
from api.schemas import RankingExplanationRequest
from api.dependencies import load_backend

async def test():
    backend = load_backend()
    request = RankingExplanationRequest(
        candidate_a_filename='tmpjo7vo9q_.pdf',
        candidate_b_filename='tmpuc_7oc3x.pdf',
        jd='Senior Python Developer'
    )
    result = await explain_ranking(request, {})
    print('Real GenAI path:')
    print('generated_by:', result.get('generated_by'))
    print('model:', result.get('model'))
    print('Summary:', result.get('summary', '')[:200])
    print('Key factors:', len(result.get('key_factors', [])))
    print('Evidence count:', len(result.get('evidence', [])))
    print('Strengths A:', len(result.get('strengths_of_a', [])))
    print('Strengths B:', len(result.get('strengths_of_b', [])))
    print('Gaps B:', len(result.get('gaps_for_b', [])))
    # Check for fabricated content
    strengths_all = result.get('strengths_of_a', []) + result.get('strengths_of_b', [])
    evidence_all = result.get('evidence', [])
    has_fabricated_skills = any('fabricated' in str(s).lower() for s in result.get('strengths_of_a', []) + result.get('strengths_of_b', []))
    has_fabricated_exp = any('fabricated' in str(e.get('text', '')).lower() for e in result.get('evidence', []))
    print('Has fabricated skills:', has_fabricated_skills)
    print('Has fabricated exp:', has_fabricated_exp)

if __name__ == "__main__":
    asyncio.run(test())