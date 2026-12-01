import { clsx } from 'clsx';

export interface SkillItem {
  name: string;
  count: number;
  highlighted?: boolean;
}

export interface TopDetectedSkillsCardProps {
  items?: SkillItem[];
  className?: string;
}

export const TopDetectedSkillsCard = ({
  items = [],
  className,
}: TopDetectedSkillsCardProps) => {
  if (items.length === 0) {
    return (
      <div className={clsx('bg-surface-container-low border border-outline-variant/70 rounded-xl p-6 flex flex-col gap-6 shadow-lg shadow-black/20', className)}>
        <div className="flex justify-between items-center">
          <h2 className="font-headline-sm text-lg font-bold text-on-surface">Top Detected Skills</h2>
        </div>
        <div className="flex flex-col items-center justify-center py-8 text-center text-on-surface-variant">
          <span className="material-symbols-outlined text-4xl mb-2 opacity-50">psychology</span>
          <p className="font-body-md">No skills data available</p>
          <p className="font-body-sm mt-1">Run screenings to see top detected skills</p>
        </div>
      </div>
    );
  }

  return (
    <div className={clsx('bg-surface-container-low border border-outline-variant/70 rounded-xl p-6 flex flex-col gap-6 shadow-lg shadow-black/20', className)}>
      <div className="flex justify-between items-center">
        <h2 className="font-headline-sm text-lg font-bold text-on-surface">Top Detected Skills</h2>
      </div>
      <div className="flex flex-wrap gap-2.5">
        {items.map((item, index) => (
          <span
            key={index}
            className={clsx(
              'px-3.5 py-1.5 rounded-lg text-sm font-semibold flex items-center gap-2 transition-colors',
              item.highlighted
                ? 'bg-primary/10 text-primary border border-primary/30 hover:bg-primary/20 shadow-[0_0_12px_rgba(79,219,200,0.15)]'
                : 'bg-surface-container-high text-on-surface border border-outline-variant hover:border-outline-variant/70'
            )}
          >
            {item.name}
            <span className={clsx(
              'text-xs px-1.5 py-0.5 rounded flex items-center gap-2',
              item.highlighted
                ? 'bg-primary/20 text-primary-fixed'
                : 'bg-surface-container-low text-on-surface-variant'
            )}>
              {item.count}
            </span>
          </span>
        ))}
      </div>
    </div>
  );
};

export function mapTopSkills(
  skills: Record<string, number> | undefined
): SkillItem[] {
  if (!skills || Object.keys(skills).length === 0) {
    return [];
  }

  const entries = Object.entries(skills)
    .sort(([, a], [, b]) => b - a)
    .slice(0, 5)
    .map(([name, count], index) => ({
      name,
      count,
      highlighted: index < 2,
    }));

  return entries.length > 0 ? entries : [];
}