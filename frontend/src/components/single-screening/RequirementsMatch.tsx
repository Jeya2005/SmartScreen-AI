import { clsx } from 'clsx';
import type { RequirementComparison, RequirementItem } from '../../types';

interface RequirementsMatchProps {
  hasJobDescription: boolean;
  comparison?: RequirementComparison;
  className?: string;
}

const statusLabel: Record<string, string> = {
  matched: 'Evidence extracted',
  not_found: 'Not found in extraction',
  unavailable: 'Extraction unavailable',
  uncertain: 'Uncertain extraction',
};

const statusClass: Record<string, string> = {
  matched: 'text-secondary',
  not_found: 'text-tertiary',
  unavailable: 'text-on-surface-variant',
  uncertain: 'text-on-surface-variant',
};

const RequirementRow = ({ item, label }: { item: RequirementItem; label: string }) => (
  <div className="rounded-lg bg-surface-container-lowest/60 border border-outline-variant/40 p-3">
    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1">
      <span className="text-sm font-medium text-on-surface">{label}</span>
      <span className={clsx('text-xs font-semibold', statusClass[item.status] || statusClass.uncertain)}>
        {statusLabel[item.status] || statusLabel.uncertain}
      </span>
    </div>
    {item.interpretation && <p className="text-xs text-on-surface-variant mt-1">{item.interpretation}</p>}
  </div>
);

export const RequirementsMatch = ({ hasJobDescription, comparison, className }: RequirementsMatchProps) => {
  if (!hasJobDescription) {
    return (
      <section className={clsx('md:col-span-7 bg-surface-container rounded-xl p-6 shadow-xl', className)}>
        <h3 className="font-headline-sm text-on-surface font-semibold mb-2">JD requirement evidence</h3>
        <p className="text-sm text-on-surface-variant">Not assessed because no job description was supplied.</p>
      </section>
    );
  }

  const skills = comparison?.skills || [];
  const experience = comparison?.experience || null;
  const education = comparison?.education || [];
  const unavailable = comparison?.unavailable_evidence || [];
  const isEmpty = skills.length === 0 && !experience && education.length === 0;

  return (
    <section className={clsx('md:col-span-7 bg-surface-container rounded-xl p-6 shadow-xl flex flex-col gap-3', className)}>
      <div>
        <h3 className="font-headline-sm text-on-surface font-semibold">JD requirement evidence</h3>
        <p className="text-xs text-on-surface-variant mt-1">Deterministic extraction comparison. It is not a weighted fit score or a verification of qualifications.</p>
      </div>
      {isEmpty && <p className="text-sm text-on-surface-variant">No structured requirements were extracted from this job description.</p>}
      {skills.map((item) => <RequirementRow key={item.requirement_id} item={item} label={`Skill term: ${item.term || 'Unnamed requirement'}`} />)}
      {experience && <RequirementRow key={experience.requirement_id} item={experience} label={`Minimum experience: ${experience.minimum_years_required ?? '—'} years`} />}
      {education.map((item) => <RequirementRow key={item.requirement_id} item={item} label={`Education: ${item.degree_level_required || 'Degree requirement'}`} />)}
      {unavailable.length > 0 && (
        <div className="rounded-lg border border-outline-variant/40 p-3">
          <p className="text-xs font-semibold text-on-surface mb-1">Unavailable evidence</p>
          {unavailable.map((message, index) => <p key={index} className="text-xs text-on-surface-variant">{message}</p>)}
        </div>
      )}
      <p className="text-[11px] text-on-surface-variant">“Not found in extraction” means the parser did not locate matching evidence. It does not prove the candidate lacks the qualification.</p>
    </section>
  );
};
