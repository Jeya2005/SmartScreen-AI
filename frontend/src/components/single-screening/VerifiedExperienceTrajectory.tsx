import { clsx } from 'clsx';

export interface ExperienceItem {
  period: string;
  duration: string;
  durationLabel: string;
  durationColor?: 'primary' | 'outline';
  role: string;
  company: string;
  location: string;
  description: string;
}

export interface VerifiedExperienceTrajectoryProps {
  items: ExperienceItem[];
  className?: string;
}

export const VerifiedExperienceTrajectory = ({
  items,
  className,
}: VerifiedExperienceTrajectoryProps) => {
  return (
    <div className={clsx('md:col-span-12 bg-surface-container rounded-xl p-6 shadow-xl', className)}>
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 mb-3">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-surface-container-high flex items-center justify-center">
            <span className="material-symbols-outlined text-primary text-[18px]">timeline</span>
          </div>
          <h3 className="font-headline-sm text-headline-sm text-on-surface font-semibold">Experience Extracted from Resume</h3>
        </div>
        <span className="font-label-sm text-label-sm text-on-surface-variant">Not independently verified</span>
      </div>
      <p className="font-body-sm text-on-surface-variant mb-5">
        The entries below reflect information parsed from the candidate-provided resume. Dates, roles, employers, and durations have not been independently confirmed.
      </p>

      {items.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {items.map((item, index) => (
            <div key={`${item.role}-${item.company}-${index}`} className="p-4 rounded-lg bg-surface-container-lowest flex flex-col justify-between">
              <div>
                <div className="flex flex-col gap-1 mb-2">
                  <span className="font-label-sm text-label-sm text-on-surface-variant font-semibold">{item.period}</span>
                  <span className="self-start px-2 py-0.5 rounded text-[10px] font-mono bg-surface-container text-on-surface-variant">
                    {item.durationLabel}
                  </span>
                </div>
                <h4 className="font-label-md text-label-md text-on-surface font-semibold">{item.role}</h4>
                <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">{item.company} • {item.location}</p>
                <p className="font-body-sm text-body-sm text-on-surface-variant mt-2">{item.description}</p>
                <p className="font-label-sm text-label-sm text-on-surface-variant mt-2">{item.duration}</p>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <p className="font-body-sm text-on-surface-variant">No work-history entries were extracted from the supplied resume.</p>
      )}
    </div>
  );
};
