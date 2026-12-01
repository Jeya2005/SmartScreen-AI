import { clsx } from 'clsx';

export interface StrengthItem {
  text: string;
}

export interface GapItem {
  text: string;
}

export interface ExecutiveAISynthesisProps {
  summary: string;
  processingTime?: string;
  strengths: StrengthItem[];
  gaps: GapItem[];
  className?: string;
}

export const ExecutiveAISynthesis = ({
  summary,
  processingTime = 'Not reported',
  strengths,
  gaps,
  className,
}: ExecutiveAISynthesisProps) => {
  return (
    <div className={clsx('md:col-span-12 bg-surface-container rounded-xl p-6 shadow-xl relative', className)}>
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-primary/10 flex items-center justify-center">
            <span className="material-symbols-outlined text-primary text-[18px]">spark</span>
          </div>
          <h3 className="font-headline-sm text-headline-sm text-on-surface font-semibold">Screening summary</h3>
        </div>
        <span className="font-label-sm text-label-sm text-on-surface-variant bg-surface-container-low px-2 py-1 rounded">
          Processed in {processingTime}
        </span>
      </div>
      <div className="bg-surface-container-lowest/80 rounded-lg p-4 shadow-inner flex flex-col gap-4">
        <p className="font-body-md text-body-md text-on-surface leading-relaxed">{summary}</p>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-1 pt-1">
          {/* Strengths Column */}
          <div className="flex flex-col gap-2">
            <span className="font-label-sm text-label-sm text-secondary font-semibold uppercase tracking-wider flex items-center gap-1">
              <span className="material-symbols-outlined text-[16px]">thumb_up</span>
              Matched JD skill terms (extraction only)
            </span>
            <ul className="flex flex-col gap-1.5 text-on-surface-variant font-body-sm text-body-sm">
              {strengths.map((strength, index) => (
                <li key={index} className="flex items-start gap-2">
                  <span className="material-symbols-outlined text-primary text-[16px] shrink-0 mt-0.5">check_circle</span>
                  <span>{strength.text}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Flag / Consideration Column */}
          <div className="flex flex-col gap-2">
            <span className="font-label-sm text-label-sm text-tertiary font-semibold uppercase tracking-wider flex items-center gap-1">
              <span className="material-symbols-outlined text-[16px]">flag</span>
              JD skill terms not found in extraction
            </span>
            <ul className="flex flex-col gap-1.5 text-on-surface-variant font-body-sm text-body-sm">
              {gaps.map((gap, index) => (
                <li key={index} className="flex items-start gap-2">
                  <span className="material-symbols-outlined text-tertiary text-[16px] shrink-0 mt-0.5">info</span>
                  <span>{gap.text}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
};