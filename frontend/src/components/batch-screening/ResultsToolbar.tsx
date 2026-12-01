import { clsx } from 'clsx';
import { Button } from '../ui/Button';

interface ResultsToolbarProps {
  scoredCount: number;
  totalCount: number;
  failedCount: number;
  sortBy: 'rank' | 'jd_semantic_similarity' | 'name';
  onSortChange: (sortBy: 'rank' | 'jd_semantic_similarity' | 'name') => void;
  onExport: () => void;
  isExporting?: boolean;
  className?: string;
}

export const ResultsToolbar = ({ scoredCount, totalCount, failedCount, sortBy, onSortChange, onExport, isExporting, className }: ResultsToolbarProps) => (
  <div className={clsx('p-4 md:px-6 border-b border-outline-variant/40 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-surface-container/60 shrink-0', className)}>
    <div className="flex flex-col gap-1">
      <h2 className="font-headline-sm text-[1.125rem] font-semibold text-on-surface">Batch Outcomes</h2>
      <span className="text-xs text-on-surface-variant">{scoredCount} processed · {failedCount} failed/rejected · {totalCount} total</span>
    </div>
    <div className="flex items-center gap-2.5 w-full sm:w-auto overflow-x-auto pb-1 sm:pb-0">
      <select value={sortBy} onChange={(event) => onSortChange(event.target.value as ResultsToolbarProps['sortBy'])} className="sort-select" aria-label="Sort results">
        <option value="rank">Sort by: Backend rank</option>
        <option value="jd_semantic_similarity">Sort by: JD semantic similarity</option>
        <option value="name">Sort by: Name</option>
      </select>
      <Button variant="secondary" size="sm" onClick={onExport} disabled={isExporting || totalCount === 0} isLoading={isExporting} leftIcon={<span className="material-symbols-outlined text-[18px]">download</span>}>Export CSV</Button>
    </div>
  </div>
);
