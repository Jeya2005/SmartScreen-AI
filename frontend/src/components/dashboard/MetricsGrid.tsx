import { clsx } from 'clsx';
import { MetricCard } from './MetricCard';

export interface MetricsGridProps {
  totalScreened?: number;
  avgConfidence?: number;
  topCategory?: string;
  successfulMatches?: number;
  className?: string;
}

export const MetricsGrid = ({
  totalScreened = 0,
  avgConfidence = 0,
  topCategory = 'N/A',
  successfulMatches = 0,
  className,
}: MetricsGridProps) => {
  const metrics = [
    {
      label: 'Total Screened',
      value: totalScreened.toLocaleString(),
      trend: undefined,
    },
    {
      label: 'Avg classifier confidence',
      value: `${Math.round(avgConfidence)}%`,
      trend: undefined,
    },
    {
      label: 'Top Category',
      value: topCategory,
      // Removed progress bar to match other metric cards' visual treatment
    },
    {
      label: 'Successfully processed',
      value: successfulMatches.toLocaleString(),
      trend: undefined,
    },
  ];

  return (
    <section data-testid="metrics-grid" className={clsx('grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4', className)}>
      {metrics.map((metric, index) => (
        <MetricCard key={index} {...metric} />
      ))}
    </section>
  );
};