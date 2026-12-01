import { clsx } from 'clsx';

export interface NextActionsBarProps {
  className?: string;
}

export const NextActionsBar = ({ className }: NextActionsBarProps) => {
  return (
    <div className={clsx('md:col-span-12 flex items-start gap-3 p-4 bg-surface-container-low rounded-xl shadow-md', className)}>
      <span className="material-symbols-outlined text-primary text-[22px]">fact_check</span>
      <div className="flex flex-col gap-1">
        <span className="font-label-md text-label-md text-on-surface font-semibold">Human review required</span>
        <span className="font-body-sm text-body-sm text-on-surface-variant">
          Check extracted details against the original resume and assess the full job requirements manually.
          Screening outputs do not verify credentials, establish proficiency, or predict interview outcomes.
        </span>
      </div>
    </div>
  );
};
