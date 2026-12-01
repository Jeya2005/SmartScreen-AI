import { clsx } from 'clsx';
import { Chip } from '../ui/Chip';
import { Button } from '../ui/Button';
import type { ScreeningResponse } from '../../types';

interface ResultsTableProps {
  results: ScreeningResponse[];
  onSortChange: (sortBy: 'rank' | 'jd_semantic_similarity' | 'name') => void;
  onExplainRanking: (result: ScreeningResponse) => void;
  className?: string;
}

export const ResultsTable = ({ results, onSortChange, onExplainRanking, className }: ResultsTableProps) => {
  if (results.length === 0) return null;
  return (
    <div className={clsx('table-container', className)} role="region" aria-label="Batch screening results" tabIndex={0}>
      <table className="table">
        <thead className="table-header"><tr>
          <th className="table-th w-16 text-center"><button type="button" onClick={() => onSortChange('rank')} className="underline-offset-2 hover:underline">Rank</button></th>
          <th className="table-th"><button type="button" onClick={() => onSortChange('name')} className="underline-offset-2 hover:underline">Candidate</button></th>
          <th className="table-th">File name</th><th className="table-th">Predicted role</th>
          <th className="table-th w-48">Classifier confidence</th>
          <th className="table-th w-40"><button type="button" onClick={() => onSortChange('jd_semantic_similarity')} className="underline-offset-2 hover:underline">JD semantic similarity</button></th>
          <th className="table-th w-32 text-center">Evidence</th>
        </tr></thead>
        <tbody className="table-tbody">
          {results.map((result, index) => {
            const confidence = result.classifier_confidence ?? result.confidence;
            const semantic = result.jd_semantic_similarity;
            return (
              <tr key={result.screening_id || `${result.filename || 'candidate'}-${index}`} className="table-row">
                <td className="table-td text-center">{result.rank ?? '—'}</td>
                <td className="table-td"><div className="font-semibold text-on-surface">{result.name || 'Unknown candidate'}</div><div className="text-xs text-on-surface-variant">{result.predicted_category}</div></td>
                <td className="table-td text-sm text-on-surface-variant">{result.filename || 'Unknown'}</td>
                <td className="table-td"><Chip variant="default" size="md">{result.predicted_category}</Chip></td>
                <td className="table-td"><div className="font-medium">{Math.round(confidence)}%</div><div className="text-[11px] text-on-surface-variant">Top predicted-class probability output; not calibrated fit</div></td>
                <td className="table-td"><div className="font-medium">{semantic === null || semantic === undefined ? 'Not assessed' : `${Math.round(semantic)}%`}</div><div className="text-[11px] text-on-surface-variant">Rescaled SBERT text similarity</div></td>
                <td className="table-td text-center"><Button variant="ghost" size="sm" onClick={() => onExplainRanking(result)} disabled={!result.screening_id} aria-label={`Compare stored evidence for ${result.name || 'candidate'}`}><span className="material-symbols-outlined text-[18px]">help_outline</span></Button></td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
};
