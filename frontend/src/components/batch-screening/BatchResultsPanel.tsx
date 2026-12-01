import { clsx } from 'clsx';
import { useState } from 'react';
import type { ScreeningResponse } from '../../types';
import { ResultsToolbar } from './ResultsToolbar';
import { ResultsTable } from './ResultsTable';
import { EmptyState } from './EmptyState';
import { RankingExplanationModal } from './RankingExplanationModal';

interface BatchResultsPanelProps {
  results: ScreeningResponse[];
  sortBy: 'rank' | 'jd_semantic_similarity' | 'name';
  onSortChange: (sortBy: 'rank' | 'jd_semantic_similarity' | 'name') => void;
  onExport: () => void;
  isExporting?: boolean;
  className?: string;
}

export const BatchResultsPanel = ({ results, sortBy, onSortChange, onExport, isExporting, className }: BatchResultsPanelProps) => {
  const successful = results.filter((item) => !item.error);
  const failed = results.filter((item) => !!item.error);
  const [selected, setSelected] = useState<ScreeningResponse | null>(null);
  return (
    <section className={clsx('w-full flex-1 flex flex-col card overflow-hidden', className)}>
      <ResultsToolbar scoredCount={successful.length} totalCount={results.length} failedCount={failed.length} sortBy={sortBy} onSortChange={onSortChange} onExport={onExport} isExporting={isExporting} />
      <div className="flex-1 overflow-auto flex flex-col gap-4 p-3">
        {successful.length > 0 ? (
          <ResultsTable results={successful} onSortChange={onSortChange} onExplainRanking={setSelected} />
        ) : results.length === 0 ? <EmptyState /> : <p className="text-sm text-on-surface-variant p-3">No files were processed successfully. Review the failure details below.</p>}
        {failed.length > 0 && (
          <section className="rounded-xl border border-error/30 bg-error/5 p-4" aria-label="Failed and rejected files">
            <h3 className="font-semibold text-on-surface mb-2">Failed / rejected files ({failed.length})</h3>
            <div className="divide-y divide-outline-variant/40">
              {failed.map((item, index) => (
                <div key={`${item.screening_id || item.filename || 'failed'}-${index}`} className="py-2 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1">
                  <span className="text-sm text-on-surface break-all">{item.filename || 'Unknown file'}</span>
                  <span className="text-xs text-error">{item.error || 'Processing failed'}</span>
                </div>
              ))}
            </div>
          </section>
        )}
      </div>
      {selected && <RankingExplanationModal candidate={selected} allResults={results} onClose={() => setSelected(null)} />}
    </section>
  );
};
