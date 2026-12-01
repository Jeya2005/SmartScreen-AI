import { clsx } from 'clsx';

export interface MetricCardProps {
  label: string;
  value: string | number;
  trend?: {
    value: string;
    type: 'positive' | 'negative' | 'neutral';
    icon?: string;
  };
  progress?: {
    percentage: number;
    color?: 'primary' | 'secondary' | 'tertiary' | 'outline';
  };
  className?: string;
}

export const MetricCard = ({
  label,
  value,
  trend,
  progress,
  className,
}: MetricCardProps) => {
  const trendColors = {
    positive: 'text-primary bg-primary/10 border-primary/20',
    negative: 'text-error bg-error/10 border-error/20',
    neutral: 'text-on-surface-variant bg-surface-container-low border-outline-variant/50',
  };

  const progressGradients = {
    primary: 'from-primary-container to-primary',
    secondary: 'from-secondary-container to-secondary',
    tertiary: 'from-tertiary-container to-tertiary',
    outline: 'from-outline to-outline',
  };

  const progressShadows = {
    primary: 'shadow-[0_0_8px_rgba(79,219,200,0.5)]',
    secondary: 'shadow-[0_0_8px_rgba(98,250,227,0.3)]',
    tertiary: 'shadow-[0_0_8px_rgba(255,185,95,0.4)]',
    outline: 'none',
  };

  return (
    <div className={clsx(
      'bg-surface-container-low border border-outline-variant/70 rounded-xl p-4 flex flex-col gap-1.5',
      'hover:border-outline-variant hover:shadow-[0_8px_25px_rgba(0,0,0,0.4)]',
      'shadow-lg shadow-black/20 transition-all',
      className
    )}>
      <span className="font-label-sm text-xs text-on-surface-variant font-semibold">
        {label}
      </span>
      {progress ? (
        <>
          <div className="flex items-baseline gap-2 mt-0.5">
            <span className="font-headline-sm text-xl font-semibold text-on-surface truncate">
              {value}
            </span>
          </div>
          <div className="w-full bg-surface-container-high h-1.5 rounded-full mt-auto overflow-hidden border border-outline-variant/50">
            <div
              className={clsx(
                'bg-gradient-to-r h-full rounded-full',
                progressGradients[progress.color || 'primary'],
                progressShadows[progress.color || 'primary']
              )}
              style={{ width: `${progress.percentage}%` }}
            />
          </div>
        </>
      ) : (
        <div className="flex items-baseline gap-2.5">
          <span className="font-metric-xl text-2xl md:text-3xl font-bold text-on-surface tracking-tight">
            {value}
          </span>
          {trend && (
            <span className={clsx(
              'text-xs font-semibold flex items-center bg-opacity-10 px-2 py-0.5 rounded-full border',
              trendColors[trend.type]
            )}>
              {trend.icon && <span className="material-symbols-outlined text-[14px] mr-0.5">{trend.icon}</span>}
              {trend.value}
            </span>
          )}
        </div>
      )}
    </div>
  );
};