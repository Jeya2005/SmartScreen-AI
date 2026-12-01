import { clsx } from 'clsx';

export interface CircularMatchGaugeProps {
  percentage: number;
  label?: string;
  size?: number;
  strokeWidth?: number;
  className?: string;
  subLabel?: string;
}

export const CircularMatchGauge = ({
  percentage,
  label = 'Score',
  size = 112,
  strokeWidth = 8,
  className,
  subLabel,
}: CircularMatchGaugeProps) => {
  const safePercentage = Math.max(0, Math.min(100, percentage));
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (safePercentage / 100) * circumference;

  return (
    <div className={clsx('flex flex-col items-center justify-center shrink-0 p-4 bg-surface-container-lowest/60 rounded-xl px-4 shadow-inner', className)}>
      <div className="relative w-28 h-28 flex items-center justify-center">
        <svg className="w-full h-full transform -rotate-90" viewBox="0 0 100 100" aria-hidden="true">
          <circle className="text-surface-container-high" cx="50" cy="50" fill="none" r={radius / (size / 100)} stroke="currentColor" strokeWidth={(strokeWidth / size) * 100} />
          <circle className="text-primary transition-all duration-1000 ease-out" cx="50" cy="50" fill="none" r={radius / (size / 100)} stroke="currentColor" strokeDasharray={circumference / (size / 100)} strokeDashoffset={offset / (size / 100)} strokeLinecap="round" strokeWidth={(strokeWidth / size) * 100} />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
          <span className="font-headline-lg text-headline-lg font-bold text-on-surface leading-none tracking-tight">
            {Math.round(safePercentage)}<span className="font-label-sm text-label-sm text-primary">%</span>
          </span>
          <span className="font-mono text-[9px] uppercase tracking-wider text-outline mt-0.5">{label}</span>
        </div>
      </div>
      {subLabel && <span className="font-label-sm text-label-sm text-on-surface-variant mt-2 text-center">{subLabel}</span>}
    </div>
  );
};
