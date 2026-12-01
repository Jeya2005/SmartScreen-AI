import { clsx } from 'clsx';

export interface CategoryItem {
  name: string;
  percentage: number;
  color: 'primary' | 'secondary' | 'tertiary' | 'outline';
}

export interface CategoryDistributionCardProps {
  items?: CategoryItem[];
  className?: string;
}

const progressGradients = {
  primary: 'from-primary-container to-primary',
  secondary: 'from-secondary-container to-secondary',
  tertiary: 'from-tertiary-container to-tertiary',
  outline: 'from-outline to-outline',
};

const progressShadows = {
  primary: 'shadow-[0_0_8px_rgba(79,219,200,0.4)]',
  secondary: 'shadow-[0_0_8px_rgba(98,250,227,0.3)]',
  tertiary: 'shadow-[0_0_8px_rgba(255,185,95,0.4)]',
  outline: 'none',
};

const percentageColors = {
  primary: 'text-primary',
  secondary: 'text-secondary-fixed',
  tertiary: 'text-tertiary',
  outline: 'text-outline',
};

const categoryColors: Record<string, 'primary' | 'secondary' | 'tertiary' | 'outline'> = {
  Engineering: 'primary',
  Product: 'secondary',
  Design: 'tertiary',
  Sales: 'outline',
  Data: 'tertiary',
  Marketing: 'secondary',
  Operations: 'outline',
  Finance: 'primary',
  HR: 'tertiary',
  Other: 'outline',
};

export const CategoryDistributionCard = ({
  items,
  className,
}: CategoryDistributionCardProps) => {
  const displayItems = items || [];

  if (displayItems.length === 0) {
    return (
      <div className={clsx('bg-surface-container-low border border-outline-variant/70 rounded-xl p-6 flex flex-col gap-6 shadow-lg shadow-black/20', className)}>
        <div className="flex justify-between items-center">
          <h2 className="font-headline-sm text-lg font-bold text-on-surface">Category Distribution</h2>
        </div>
        <div className="flex flex-col items-center justify-center py-8 text-center text-on-surface-variant">
          <span className="material-symbols-outlined text-4xl mb-2 opacity-50">analytics</span>
          <p className="font-body-md">No category data available</p>
          <p className="font-body-sm mt-1">Run screenings to see category distribution</p>
        </div>
      </div>
    );
  }

  return (
    <div className={clsx('bg-surface-container-low border border-outline-variant/70 rounded-xl p-6 flex flex-col gap-6 shadow-lg shadow-black/20', className)}>
      <div className="flex justify-between items-center">
        <h2 className="font-headline-sm text-lg font-bold text-on-surface">Category Distribution</h2>
      </div>
      <div className="flex flex-col gap-5 font-body-sm text-base">
        {displayItems.map((item, index) => (
          <div key={index} className="flex flex-col gap-2">
            <div className="flex justify-between text-on-surface-variant font-medium">
              <span className="font-medium text-sm">{item.name}</span>
              <span className={clsx('font-semibold', percentageColors[item.color])}>
                {item.percentage}%
              </span>
            </div>
            <div className="w-full bg-surface-container-high h-2 rounded-full overflow-hidden border border-outline-variant/50">
              <div
                className={clsx(
                  'bg-gradient-to-r h-full rounded-full',
                  progressGradients[item.color],
                  progressShadows[item.color]
                )}
                style={{ width: `${item.percentage}%` }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export function mapCategoryDistribution(
  distribution: Record<string, number> | undefined
): CategoryItem[] {
  if (!distribution || Object.keys(distribution).length === 0) {
    return [];
  }

  const total = Object.values(distribution).reduce((a, b) => a + b, 0);

  const entries = Object.entries(distribution)
    .sort(([, a], [, b]) => b - a)
    .map(([name, count]) => ({
      name,
      percentage: total > 0 ? Math.round((count / total) * 100) : 0,
      color: categoryColors[name] || 'primary',
    }));

  return entries.length > 0 ? entries : [];
}