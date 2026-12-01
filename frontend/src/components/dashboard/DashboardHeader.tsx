import { clsx } from 'clsx';

export interface DashboardHeaderProps {
  className?: string;
}

export const DashboardHeader = ({ className }: DashboardHeaderProps) => {
  return (
    <div className={clsx('flex flex-col gap-1 px-4 md:px-8', className)}>
      <h1 className="font-headline-lg text-3xl font-bold text-on-surface tracking-tight">Overview</h1>
      <p className="font-body-sm text-sm text-on-surface-variant">
        Screening records, classifier confidence and recent activity.
      </p>
    </div>
  );
};