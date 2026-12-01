import { clsx } from 'clsx';

export interface ScreeningItem {
  name: string;
  role: string;
  jdSemanticSimilarity?: number | null;
  timeAgo: string;
}

export interface RecentScreeningsCardProps { items?: ScreeningItem[]; className?: string; }

export const RecentScreeningsCard = ({ items = [], className }: RecentScreeningsCardProps) => (
  <section className={clsx('bg-surface-container-low border border-outline-variant/70 rounded-xl flex flex-col overflow-hidden shadow-lg shadow-black/20', className)}>
    <div className="p-4 sm:px-6 border-b border-outline-variant/70 bg-surface-container-high/40">
      <h2 className="font-headline-sm text-lg font-bold text-on-surface">Recent Screenings</h2>
      <p className="text-xs text-on-surface-variant mt-1">Semantic similarity is shown only when a job description was supplied; it is not a hiring-fit status.</p>
    </div>
    {items.length === 0 ? (
      <div className="flex flex-col items-center justify-center py-8 text-center text-on-surface-variant"><span className="material-symbols-outlined text-4xl mb-2 opacity-50">history</span><p className="font-body-md">No recent screenings</p><p className="font-body-sm mt-1">Screen candidates to see history here</p></div>
    ) : (
      <div className="divide-y divide-outline-variant/50">
        {items.map((item, index) => (
          <div key={`${item.name}-${item.timeAgo}-${index}`} className="p-3 sm:px-4 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 hover:bg-surface-container-high/50">
            <div className="flex items-center gap-3"><div className="w-10 h-10 rounded-full flex items-center justify-center border bg-primary/10 text-primary"><span className="material-symbols-outlined">person</span></div><div><h3 className="text-sm font-semibold text-on-surface">{item.name}</h3><p className="text-xs text-on-surface-variant">{item.role}</p></div></div>
            <div className="flex flex-col items-start sm:items-end"><span className="text-sm font-semibold text-on-surface">{item.jdSemanticSimilarity === null || item.jdSemanticSimilarity === undefined ? 'JD similarity not assessed' : `JD semantic similarity: ${item.jdSemanticSimilarity}%`}</span><span className="text-xs text-on-surface-variant">{item.timeAgo}</span></div>
          </div>
        ))}
      </div>
    )}
  </section>
);
