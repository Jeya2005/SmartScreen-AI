import { clsx } from 'clsx';
import { Chip } from '../ui/Chip';

export interface CompetencyItem {
  name: string;
  years?: string;
  level?: 'lead' | 'core' | 'standard';
  iconColor?: 'primary' | 'secondary' | 'outline';
}

export interface CoreCompetenciesProps {
  items: CompetencyItem[];
  secondaryItems?: string[];
  className?: string;
}

export const CoreCompetencies = ({
  items,
  secondaryItems = [],
  className,
}: CoreCompetenciesProps) => {
  return (
    <div className={clsx('md:col-span-5 bg-surface-container rounded-xl p-6 shadow-xl flex flex-col justify-between', className)}>
      <div>
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-surface-container-high flex items-center justify-center">
              <span className="material-symbols-outlined text-secondary text-[18px]">token</span>
            </div>
            <h3 className="font-headline-sm text-headline-sm text-on-surface font-semibold">Detected Skill Terms</h3>
          </div>
          <span className="font-label-sm text-label-sm text-on-surface-variant">Extracted terms</span>
        </div>

        {/* Pill Badges */}
        <div className="flex flex-wrap gap-2">
          {items.length > 0 ? items.map((item, index) => {
            const bgClass = item.iconColor === 'secondary' ? 'bg-secondary/10 hover:bg-secondary/20' : item.iconColor === 'outline' ? 'bg-surface-container-high hover:bg-surface-bright' : 'bg-primary/10 hover:bg-primary/20';
            const iconBgClass = item.iconColor === 'secondary' ? 'bg-secondary' : item.iconColor === 'outline' ? 'bg-outline' : 'bg-primary';

            return (
              <Chip
                key={index}
                variant="default"
                size="md"
                className={clsx('px-3 py-1.5 rounded-full font-label-md text-label-md font-medium shadow-sm cursor-default transition-colors', bgClass)}
                icon={<span className={clsx('w-1.5 h-1.5 rounded-full', iconBgClass)} />}
              >
                {item.name}
                {item.years && (
                  <span className="text-[11px] font-mono" style={{ color: item.iconColor === 'secondary' ? '#44e2cd' : item.iconColor === 'outline' ? '#859490' : '#4fdbc8' }}>
                    {item.years}
                  </span>
                )}
              </Chip>
            );
          }) : (
            <p className="font-body-sm text-on-surface-variant">No skill terms were extracted from the supplied resume.</p>
          )}
          {secondaryItems.map((item, index) => (
            <Chip key={`secondary-${index}`} variant="default" size="sm" className="px-3 py-1 rounded-md bg-surface-container-lowest text-on-surface-variant font-label-sm text-label-sm">
              {item}
            </Chip>
          ))}
        </div>
      </div>

      {/* Provenance note for extracted skill terms. */}
      {items.length > 0 && (
        <div className="mt-4 p-3 rounded-lg bg-surface-container-lowest flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-secondary text-[16px]">fact_check</span>
            <span className="font-label-sm text-label-sm text-on-surface-variant">Skill extraction source</span>
          </div>
          <span className="font-mono text-[11px] text-on-surface-variant">Resume text • Not independently verified</span>
        </div>
      )}
    </div>
  );
};