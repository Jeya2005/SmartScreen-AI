import { clsx } from 'clsx';

export interface TabItem {
  id: string;
  label: string;
  icon: string;
}

export interface CandidateTabsProps {
  tabs: TabItem[];
  activeTab: string;
  onTabChange: (tabId: string) => void;
  className?: string;
}

export const CandidateTabs = ({ tabs, activeTab, onTabChange, className }: CandidateTabsProps) => (
  <div className={clsx('mt-6 pt-2 flex items-center bg-surface-container-lowest/40 rounded-lg p-1', className)} role="tablist" aria-label="Candidate evidence sections">
    <div className="flex items-center gap-1 flex-wrap">
      {tabs.map((tab) => {
        const isActive = activeTab === tab.id;
        return (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={isActive}
            onClick={() => onTabChange(tab.id)}
            className={clsx(
              'px-4 py-2 rounded-md font-label-md text-label-md transition-all flex items-center gap-1.5',
              isActive
                ? 'bg-primary-container text-on-primary-container font-semibold shadow-sm'
                : 'text-on-surface-variant hover:text-on-surface hover:bg-surface-container-high'
            )}
          >
            <span className="material-symbols-outlined text-[18px]">{tab.icon}</span>
            {tab.label}
          </button>
        );
      })}
    </div>
  </div>
);
