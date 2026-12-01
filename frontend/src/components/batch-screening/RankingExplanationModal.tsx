import { Button } from '../ui/Button';
import type { ScreeningResponse, RankingExplanationResponse } from '../../types';
import { apiClient } from '../../api/client';
import { useState, useEffect } from 'react';

interface RankingExplanationModalProps {
  candidate: ScreeningResponse;
  allResults: ScreeningResponse[];
  onClose: () => void;
}

export const RankingExplanationModal = ({
  candidate,
  allResults,
  onClose,
}: RankingExplanationModalProps) => {
  const [explanation, setExplanation] = useState<RankingExplanationResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!candidate) return;

    const fetchExplanation = async () => {
      setIsLoading(true);
      setError(null);

      const others = allResults.filter(
        (r) => r.screening_id !== candidate.screening_id && !r.error
      );
      const otherCandidate = others.find((c) => c.rank && c.rank !== candidate.rank);

      if (!otherCandidate) {
        setError('No other candidate to compare with');
        setIsLoading(false);
        return;
      }

      try {
        const [candidateA, candidateB] = candidate.rank && otherCandidate.rank && candidate.rank < otherCandidate.rank
          ? [candidate, otherCandidate]
          : [otherCandidate, candidate];

        if (!candidateA.screening_id || !candidateB.screening_id) {
          throw new Error('Stable screening IDs are missing; rerun this screening before requesting an evidence comparison.');
        }
        const response = await apiClient.explainRanking({
          screening_a_id: candidateA.screening_id,
          screening_b_id: candidateB.screening_id,
        });

        setExplanation(response);
      } catch (err) {
        const message = err instanceof Error ? err.message : 'Failed to generate explanation';
        setError(message);
      } finally {
        setIsLoading(false);
      }
    };

    fetchExplanation();
  }, [candidate, allResults]);


  // Loading state
  if (isLoading) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
        <div className="bg-surface-container rounded-xl p-8 max-w-2xl w-full mx-4">
          <div className="flex items-center justify-center gap-3">
            <div className="w-8 h-8 border-4 border-primary border-t-transparent rounded-full animate-spin"></div>
            <span className="font-body-lg text-on-surface">Loading stored ranking evidence...</span>
          </div>
        </div>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
        <div className="bg-surface-container rounded-xl p-6 max-w-md w-full mx-4">
          <div className="flex items-center gap-3 mb-4">
            <span className="material-symbols-outlined text-error text-3xl">error</span>
            <h3 className="font-headline-md text-error">Evidence Review Unavailable</h3>
          </div>
          <p className="text-on-surface-variant mb-2">
            The system could not retrieve enough stored evidence to prepare a candidate comparison. No ranking rationale has been inferred.
          </p>
          <p className="text-on-surface-variant mb-4 text-sm">{error}</p>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={onClose}>Close</Button>

          </div>
        </div>
      </div>
    );
  }

  if (!explanation) return null;

  const hasKeyFactors = explanation.key_factors && explanation.key_factors.length > 0;
  const hasGaps = explanation.gaps_for_b && explanation.gaps_for_b.length > 0;
  const hasEvidence = explanation.evidence && explanation.evidence.length > 0;
  const hasStrengthsA = explanation.strengths_of_a && explanation.strengths_of_a.length > 0;
  const hasStrengthsB = explanation.strengths_of_b && explanation.strengths_of_b.length > 0;

  // Main modal content
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="bg-surface-container rounded-xl max-w-4xl w-full max-h-[90vh] overflow-hidden flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-outline-variant/40 shrink-0">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center">
              <span className="material-symbols-outlined text-primary text-2xl">psychology</span>
            </div>
            <div>
              <h2 className="font-headline-md text-on-surface">Ranking Evidence Review</h2>
              <p className="font-body-sm text-on-surface-variant">
                {explanation.candidate_a.name} (Rank #{explanation.candidate_a.rank}) vs {explanation.candidate_b.name} (Rank #{explanation.candidate_b.rank})
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="text-on-surface-variant hover:text-on-surface p-2 rounded-lg hover:bg-surface-container transition-colors"
            aria-label="Close explanation"
          >
            <span className="material-symbols-outlined text-2xl">close</span>
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-4 md:p-6 space-y-6">
          {/* Summary */}
          <div className="bg-surface-container-lowest/50 rounded-xl p-4 border border-outline-variant/40">
            <h3 className="font-headline-sm text-on-surface mb-2">Evidence assessment</h3>
            <p className="font-body-md text-on-surface">{explanation.summary}</p>
          </div>

          {/* Key Factors */}
          {hasKeyFactors && (
            <div>
              <h3 className="font-headline-sm text-on-surface mb-3 flex items-center gap-2">
                <span className="material-symbols-outlined text-primary">tune</span>
                Requirement evidence comparison
              </h3>
              <div className="space-y-2">
                {explanation.key_factors.map((factor, index) => (
                  <div key={index} className="bg-surface-container-lowest/50 rounded-xl p-4 border border-outline-variant/40">
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="font-label-md text-on-surface font-semibold">{factor.factor}</span>
                          <span className="px-2 py-0.5 rounded text-xs font-semibold bg-primary/10 text-primary">
                            {factor.impact === 'favors_a' ? 'Favors A' : factor.impact === 'favors_b' ? 'Favors B' : 'Neutral'}
                          </span>
                        </div>
                        <p className="font-body-sm text-on-surface-variant mt-1">{factor.explanation}</p>
                        <div className="flex items-center gap-4 mt-2 text-sm">
                          <span className="text-on-surface-variant">A: <span className="font-mono text-primary">{factor.candidate_a_value}</span></span>
                          <span className="text-on-surface-variant">B: <span className="font-mono text-tertiary">{factor.candidate_b_value}</span></span>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Only display explicitly stored matched skill terms; do not label them as strengths. */}
          {(hasStrengthsA || hasStrengthsB) && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {hasStrengthsA && (
                <div className="bg-primary/5 border border-primary/20 rounded-xl p-4">
                  <h4 className="font-label-md text-primary font-semibold mb-2">Matched JD skill terms — {explanation.candidate_a.name}</h4>
                  <ul className="space-y-1">
                    {explanation.strengths_of_a.map((term, index) => <li key={index} className="font-body-sm text-on-surface">{term}</li>)}
                  </ul>
                </div>
              )}
              {hasStrengthsB && (
                <div className="bg-tertiary/5 border border-tertiary/20 rounded-xl p-4">
                  <h4 className="font-label-md text-tertiary font-semibold mb-2">Matched JD skill terms — {explanation.candidate_b.name}</h4>
                  <ul className="space-y-1">
                    {explanation.strengths_of_b.map((term, index) => <li key={index} className="font-body-sm text-on-surface">{term}</li>)}
                  </ul>
                </div>
              )}
            </div>
          )}

          {/* Gaps for B */}
          {hasGaps && (
            <div className="bg-tertiary/5 border border-tertiary/20 rounded-xl p-4">
              <h4 className="font-label-md text-tertiary font-semibold mb-2 flex items-center gap-1.5">
                <span className="material-symbols-outlined text-[16px]">flag</span>
                JD skill terms not found in extracted resume — {explanation.candidate_b.name}
              </h4>
              <ul className="space-y-1">
                {explanation.gaps_for_b.map((g, i) => (
                  <li key={i} className="font-body-sm text-on-surface flex items-center gap-1.5">
                    <span className="material-symbols-outlined text-tertiary text-[14px]">info</span>
                    {g}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {!hasKeyFactors && !hasEvidence && !hasStrengthsA && !hasStrengthsB && !hasGaps && (
            <div className="rounded-xl border border-outline-variant/50 bg-surface-container-low p-4">
              <h3 className="font-label-md text-on-surface font-semibold mb-1">No evidence-backed ranking rationale available</h3>
              <p className="font-body-sm text-on-surface-variant">
                The stored screening records do not contain enough candidate-specific evidence to explain the ordering.
                No strengths, skill gaps, or causal ranking factors have been inferred.
              </p>
            </div>
          )}

          {/* Evidence */}
          {hasEvidence && (
            <div>
              <h3 className="font-headline-sm text-on-surface mb-3 flex items-center gap-2">
                <span className="material-symbols-outlined text-secondary">description</span>
                Supporting Evidence
              </h3>
              <div className="space-y-2">
                {explanation.evidence.map((ev, index) => (
                  <div key={index} className="bg-surface-container-lowest/50 rounded-lg p-3 border border-outline-variant/40">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="font-label-sm text-on-surface font-medium">{ev.claim}</span>
                      <span className="px-2 py-0.5 rounded text-xs font-mono bg-primary/10 text-primary">
                        Candidate {ev.candidate}
                      </span>
                      <span className="text-on-surface-variant text-xs">({ev.source})</span>
                    </div>
                    <p className="font-body-sm text-on-surface-variant ml-8">{ev.text}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="border-t border-outline-variant/40 pt-4">
            <p className="font-body-sm text-on-surface-variant">
              This view reports only fields retained in screening history. It does not independently verify resume claims
              and should not be treated as a complete or causal explanation of candidate ranking.
            </p>
          </div>
        </div>

        {/* Footer */}
        <div className="flex justify-end gap-2 p-4 border-t border-outline-variant/40 shrink-0">
          <Button variant="secondary" onClick={onClose}>
            Close
          </Button>
        </div>
      </div>
    </div>
  );
};
