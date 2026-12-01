import { clsx } from 'clsx';

export interface TelemetryBarProps {
  className?: string;
  isProcessing?: boolean;
}

export const TelemetryBar = ({
  className,
  isProcessing = false,
}: TelemetryBarProps) => {
  return (
    <div className={clsx('flex items-center justify-between py-2 mb-4 bg-surface-container-lowest/80 px-4 rounded-lg shadow-sm', className)}>
      <div className="flex items-center gap-3">
        <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-primary/10 text-primary font-mono text-[11px]">
          <span className={`w-1.5 h-1.5 rounded-full bg-primary ${isProcessing ? 'animate-pulse' : ''}`} />
          {isProcessing ? 'Screening in progress' : 'Resume screening'}
        </span>
      </div>
      <span className="flex items-center gap-1 text-on-surface-variant font-label-sm text-label-sm">
        <span className="material-symbols-outlined text-[15px]">info</span>
        Decision support only • Human review required
      </span>
    </div>
  );
};
