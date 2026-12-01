import { useState, useMemo } from 'react';
import { clsx } from 'clsx';
import { CandidateHero } from './CandidateHero';
import { CandidateTabs } from './CandidateTabs';
import { ExecutiveAISynthesis } from './ExecutiveAISynthesis';
import { RequirementsMatch } from './RequirementsMatch';
import { CoreCompetencies } from './CoreCompetencies';
import { VerifiedExperienceTrajectory } from './VerifiedExperienceTrajectory';
import type { ScreeningResponse } from '../../types';

interface CandidateEvaluationPanelProps {
  result: ScreeningResponse;
  processingTimeMs?: number | null;
  className?: string;
}

const EXPERIENCE_LEVEL_MAP: Record<number, string> = {
  0: '0 Yrs Exp',
  1: '1 Yr Exp',
  2: '2 Yrs Exp',
  3: '3 Yrs Exp',
  4: '4 Yrs Exp',
  5: '5 Yrs Exp',
  6: '6 Yrs Exp',
  7: '7 Yrs Exp',
  8: '8 Yrs Exp',
  9: '9 Yrs Exp',
  10: '10 Yrs Exp',
};

const getExperienceString = (years?: number | null): string => {
  if (years === undefined || years === null) return 'Experience not extracted';
  const yearsLabel = EXPERIENCE_LEVEL_MAP[Math.min(Math.round(years), 10)] || `${years} Yrs Exp`;
  return `${yearsLabel} (resume extraction)`;
};

export const CandidateEvaluationPanel = ({ result, processingTimeMs, className }: CandidateEvaluationPanelProps) => {
  const [activeTab, setActiveTab] = useState<string>('summary');

  const tabs = [
    { id: 'summary', label: 'Summary', icon: 'auto_awesome' },
    { id: 'skills', label: 'Skills Analysis', icon: 'psychology' },
    { id: 'experience', label: 'Experience Detail', icon: 'history_edu' },
    { id: 'reasoning', label: 'Feature Signals', icon: 'neurology' },
  ];

  const candidateData = useMemo(() => {
    // Keep the backend's two outputs separate. Neither is a calibrated
    // candidate-fit or interview-success probability.
    const confidencePercent = Math.round(result.classifier_confidence ?? result.confidence);
    const jdMatchValue = result.jd_semantic_similarity ?? result.jd_match_score;
    const jdMatchPercent = Math.round(jdMatchValue);
    const hasJobDescription = Boolean(result.job_description_provided);
    const hasPrediction = Boolean(
      result.predicted_category && result.predicted_category !== 'N/A' && !result.error
    );

    const experience = result.experience || {};
    const experienceDetails = experience.details || [];
    const extractedTotalYears = experience.total_years ?? undefined;
    // A default zero with no extracted positions is absence of evidence, not
    // evidence that the candidate has zero years of experience.
    const totalYears = extractedTotalYears === 0 && experienceDetails.length === 0
      ? undefined
      : extractedTotalYears;

    const skills = result.skills || {};
    // Backend skills don't include years, so we don't fabricate them
    const primarySkills = Object.entries(skills)
      .flatMap(([, skillList]) => skillList.map(skill => ({ name: skill })))
      .slice(0, 6);
    const secondarySkills = Object.entries(skills)
      .flatMap(([, skillList]) => skillList.map(skill => skill))
      .slice(6, 12);

    const experienceItems = experienceDetails.map(detail => {
      const startDate = detail.start_date || 'Start date not extracted';
      const endDate = detail.end_date || 'End date not extracted';
      const listedAsCurrent = detail.end_date?.toLowerCase() === 'present';

      return {
        period: `${startDate} — ${endDate}`,
        duration: detail.duration_years !== undefined && detail.duration_years !== null
          ? `${detail.duration_years} YRS (extracted)`
          : 'Duration not extracted',
        durationLabel: listedAsCurrent
          ? 'LISTED AS CURRENT'
          : detail.end_date ? 'END DATE EXTRACTED' : 'END DATE NOT EXTRACTED',
        durationColor: 'outline' as const,
        role: detail.title || 'Role not extracted',
        company: detail.company || 'Company not extracted',
        location: result.location || 'Location not extracted',
        description: detail.description || 'Description not extracted',
      };
    });

    const matchedSkills = result.matched_skills || [];
    const missingSkills = result.missing_skills || [];
    const explanationText = hasJobDescription
      ? 'Review the extracted skill, experience and education evidence below. Missing extraction is not proof that a candidate lacks a qualification.'
      : 'No job description was supplied. Only classifier output and resume-extracted information are available.';

    const strengths = matchedSkills.length > 0
      ? matchedSkills.slice(0, 5).map(skill => ({
        text: `“${skill}” appears in the extracted resume and job-description skill terms. This is not a proficiency assessment.`,
      }))
      : [{
        text: hasJobDescription
          ? 'No matched skill terms were identified by the current extraction comparison.'
          : 'Not assessed because no job description was supplied.',
      }];

    const gaps = missingSkills.length > 0
      ? missingSkills.slice(0, 5).map(skill => ({
        text: `“${skill}” was extracted from the job description but not found in the extracted resume skills. This does not prove the candidate lacks the skill.`,
      }))
      : [{
        text: hasJobDescription
          ? 'No unmatched JD skill terms were returned by the current comparison. This does not establish that every job requirement is met.'
          : 'No job-description comparison was performed.',
      }];

    // These are extracted terms only; the backend does not provide verified
    // proficiency levels or years per skill.
    const coreCompetencies = primarySkills;

    return {
      confidencePercent,
      jdMatchPercent,
      hasJobDescription,
      hasPrediction,
      experienceString: getExperienceString(totalYears),
      name: result.name || 'Unknown Candidate',
      role: result.predicted_category || 'Unknown Role',
      location: result.location || 'Location not specified',
      email: result.email || 'Email not provided',
      phone: result.phone,
      experienceItems,
      strengths,
      gaps,
      coreCompetencies,
      secondarySkills,
      explanationText,
      explanation: result.explanation || [],
      matchedSkills,
      missingSkills,
      skills,
      education: result.education || [],
      processingTime: processingTimeMs !== null && processingTimeMs !== undefined ? `${processingTimeMs}ms` : 'N/A',
    };
  }, [result, processingTimeMs]);

  return (
    <div className={clsx('lg:col-span-8 flex flex-col gap-4', className)}>
      {/* Candidate details and separate model outputs */}
      <div className="bg-surface-container rounded-xl p-6 shadow-xl relative overflow-hidden">
        <div className="absolute top-0 right-0 w-96 h-96 bg-primary/5 rounded-full blur-3xl pointer-events-none" />
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 relative">
          <CandidateHero
            name={candidateData.name}
            role={candidateData.role}
            location={candidateData.location}
            email={candidateData.email}
            experience={candidateData.experienceString}
            experimentalFlag={result.experimental_flag}
          />
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 w-full md:max-w-[420px]">
            <div className="rounded-xl bg-surface-container-lowest/70 p-4 shadow-inner">
              <p className="font-label-sm text-on-surface-variant uppercase tracking-wide">Classifier confidence</p>
              <p className="font-headline-lg text-headline-lg font-bold text-on-surface mt-1">
                {candidateData.hasPrediction ? `${candidateData.confidencePercent}%` : 'Unavailable'}
              </p>
              <p className="font-body-sm text-on-surface-variant mt-1">
                Top predicted-class probability output. It is not a calibrated hiring or interview-success probability.
              </p>
            </div>
            <div className="rounded-xl bg-surface-container-lowest/70 p-4 shadow-inner">
              <p className="font-label-sm text-on-surface-variant uppercase tracking-wide">JD semantic similarity</p>
              <p className="font-headline-lg text-headline-lg font-bold text-on-surface mt-1">
                {candidateData.hasJobDescription ? `${candidateData.jdMatchPercent}%` : 'Not assessed'}
              </p>
              <p className="font-body-sm text-on-surface-variant mt-1">
                Rescaled SBERT text similarity. It is not a requirement-coverage or candidate-fit score.
              </p>
            </div>
          </div>
        </div>

        {/* Interactive Tab Navigation */}
        <CandidateTabs
          tabs={tabs}
          activeTab={activeTab}
          onTabChange={setActiveTab}
        />
      </div>

      {/* Tab Content Area */}
      <div className="grid grid-cols-1 md:grid-cols-12 gap-4">
        {activeTab === 'summary' && (
          <>
            {/* Executive Summary Card (Full Width in Tab) */}
            <ExecutiveAISynthesis
              summary={candidateData.explanationText}
              processingTime={candidateData.processingTime}
              strengths={candidateData.strengths}
              gaps={candidateData.gaps}
            />

            {/* Evidence-based JD skill-term comparison; no synthetic scores or levels. */}
            <RequirementsMatch
              hasJobDescription={candidateData.hasJobDescription}
              comparison={result.requirement_comparison}
            />

            {/* Core Competencies */}
            <CoreCompetencies
              items={candidateData.coreCompetencies}
              secondaryItems={candidateData.secondarySkills}
            />

          </>
        )}

        {activeTab === 'skills' && (
          <>
            {/* Skills Analysis - Full Width */}
            <div className="md:col-span-12 bg-surface-container rounded-xl p-6 shadow-xl">
              <h3 className="font-headline-sm text-headline-sm text-on-surface font-semibold mb-4 flex items-center gap-2">
                <span className="material-symbols-outlined text-primary">psychology</span>
                Skills Analysis
              </h3>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Matched Skills */}
                <div>
                  <h4 className="font-label-md text-label-md text-secondary font-semibold mb-3 flex items-center gap-1">
                    <span className="material-symbols-outlined text-[18px]">check_circle</span>
                    Matched JD Skill Terms ({candidateData.matchedSkills.length})
                  </h4>
                  {candidateData.matchedSkills.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {candidateData.matchedSkills.map((skill, index) => (
                        <span key={index} className="px-3 py-1.5 rounded-lg bg-primary/10 text-primary border border-primary/30 text-sm font-medium">
                          {skill}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="text-on-surface-variant">No matched skill terms were detected. {candidateData.hasJobDescription ? 'This may reflect extraction or wording differences.' : 'No job description was provided, so comparison was not performed.'}</p>
                  )}
                </div>

                {/* Missing Skills */}
                <div>
                  <h4 className="font-label-md text-label-md text-tertiary font-semibold mb-3 flex items-center gap-1">
                    <span className="material-symbols-outlined text-[18px]">flag</span>
                    JD Skill Terms Not Found in Resume Extraction ({candidateData.missingSkills.length})
                  </h4>
                  {candidateData.missingSkills.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {candidateData.missingSkills.map((skill, index) => (
                        <span key={index} className="px-3 py-1.5 rounded-lg bg-tertiary/10 text-tertiary border border-tertiary/30 text-sm font-medium">
                          {skill}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="text-on-surface-variant">{candidateData.hasJobDescription ? 'No unmatched JD skill terms were returned. This is not proof that every requirement is met.' : 'Not assessed — no job description was supplied.'}</p>
                  )}
                </div>

                {/* All Skills by Category */}
                <div className="md:col-span-2">
                  <h4 className="font-label-md text-label-md text-on-surface font-semibold mb-3 flex items-center gap-1">
                    <span className="material-symbols-outlined text-[18px]">category</span>
                    All Detected Skills by Category
                  </h4>
                  {Object.keys(candidateData.skills).length > 0 ? (
                    <div className="space-y-3">
                      {Object.entries(candidateData.skills).map(([category, skillList]) => (
                        <div key={category} className="bg-surface-container-lowest/50 p-4 rounded-lg border border-outline-variant/50">
                          <h5 className="font-label-md text-label-md text-on-surface font-semibold mb-2">{category} ({skillList.length})</h5>
                          <div className="flex flex-wrap gap-2">
                            {skillList.map((skill, index) => (
                              <span key={index} className="px-2.5 py-1 rounded bg-surface-container-high text-on-surface text-sm border border-outline-variant/50">
                                {skill}
                              </span>
                            ))}
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-on-surface-variant">No skills extracted from resume.</p>
                  )}
                </div>
              </div>
            </div>
          </>
        )}

        {activeTab === 'experience' && (
          <>
            {/* Experience Detail */}
            <VerifiedExperienceTrajectory items={candidateData.experienceItems} />

            {/* Education entries are parsed from the resume, not credential-verified. */}
            <div className="md:col-span-12 bg-surface-container rounded-xl p-6 shadow-xl">
              <h3 className="font-headline-sm text-headline-sm text-on-surface font-semibold mb-4 flex items-center gap-2">
                <span className="material-symbols-outlined text-secondary">school</span>
                Education Extracted from Resume
              </h3>
              <p className="font-body-sm text-on-surface-variant mb-4">These details are extracted from the supplied resume and have not been independently verified.</p>
              {candidateData.education.length > 0 ? (
                <div className="space-y-3">
                  {candidateData.education.map((edu, index) => (
                    <div key={index} className="bg-surface-container-lowest/50 p-4 rounded-lg border border-outline-variant/50">
                      <div className="flex items-center justify-between">
                        <div>
                          <h4 className="font-label-md text-label-md text-on-surface font-semibold">{edu.degree || 'Degree not specified'}</h4>
                          <p className="text-on-surface-variant text-sm">{edu.institution || 'Institution not specified'}</p>
                        </div>
                        {edu.year && (
                          <span className="font-mono text-sm text-primary">{edu.year}</span>
                        )}
                      </div>
                      {edu.field_of_study && (
                        <p className="text-on-surface-variant text-sm mt-1">Field: {edu.field_of_study}</p>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-on-surface-variant">No education data extracted from resume.</p>
              )}
            </div>
          </>
        )}

        {activeTab === 'reasoning' && (
          <>
            {/* Model Explanation */}
            <div className="md:col-span-12 bg-surface-container rounded-xl p-6 shadow-xl">
              <h3 className="font-headline-sm text-headline-sm text-on-surface font-semibold mb-4 flex items-center gap-2">
                <span className="material-symbols-outlined text-primary">neurology</span>
                Model Feature Signals
              </h3>

              <div className="space-y-6">
                {/* Explanation Text */}
                <div className="bg-surface-container-lowest/80 rounded-lg p-4 shadow-inner">
                  <h4 className="font-label-md text-label-md text-on-surface font-semibold mb-2">Screening summary</h4>
                  <p className="font-body-md text-body-md text-on-surface leading-relaxed">{candidateData.explanationText}</p>
                </div>

                {/* Structured Explanation Factors */}
                {candidateData.explanation.length > 0 && (
                  <div>
                    <h4 className="font-label-md text-label-md text-on-surface font-semibold mb-3">Terms returned by the model feature heuristic</h4>
                    <div className="space-y-2">
                      {candidateData.explanation.slice(0, 10).map((item, index) => (
                        <div key={index} className="bg-surface-container-lowest/50 p-3 rounded-lg border border-outline-variant/50 flex items-center justify-between">
                          <span className="font-body-sm text-on-surface">{item.feature}</span>
                          <span className="font-mono text-sm font-bold text-primary">{item.value > 0 ? '+' : ''}{item.value.toFixed(4)}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <p className="font-body-sm text-on-surface-variant">
                  Returned terms are heuristic feature signals, not SHAP values or proof that a term caused the prediction.
                </p>

                {/* Matched/Missing Skills Summary */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="bg-primary/10 border border-primary/30 p-4 rounded-lg">
                    <h4 className="font-label-md text-label-md text-primary font-semibold mb-2">Matched JD Skill Terms ({candidateData.matchedSkills.length})</h4>
                    <p className="text-on-surface-variant text-sm">{candidateData.matchedSkills.length > 0 ? candidateData.matchedSkills.join(', ') : (candidateData.hasJobDescription ? 'No matched terms were detected.' : 'Not assessed — no job description was supplied.')}</p>
                  </div>
                  <div className="bg-tertiary/10 border border-tertiary/30 p-4 rounded-lg">
                    <h4 className="font-label-md text-label-md text-tertiary font-semibold mb-2">JD Skill Terms Not Found in Resume Extraction ({candidateData.missingSkills.length})</h4>
                    <p className="text-on-surface-variant text-sm">{candidateData.missingSkills.length > 0 ? candidateData.missingSkills.join(', ') : (candidateData.hasJobDescription ? 'No unmatched terms were returned; requirements are not thereby verified.' : 'Not assessed — no job description was supplied.')}</p>
                  </div>
                </div>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
};