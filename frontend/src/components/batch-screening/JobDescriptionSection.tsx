import { clsx } from 'clsx';
import { Textarea } from '../ui/Input';

interface JobDescriptionSectionProps {
  value: string;
  onChange: (value: string) => void;
  onGenerate?: () => void;
  isGenerating?: boolean;
  className?: string;
}

export const JobDescriptionSection = ({
  value,
  onChange,
  onGenerate,
  isGenerating,
  className,
}: JobDescriptionSectionProps) => {
  return (
    <div className={clsx('flex flex-col gap-2 flex-1 min-h-[140px]', className)}>
      <div className="flex justify-between items-end">
        <label className="section-label">Target Job Description (JD)</label>
        {onGenerate && (
          <button
            type="button"
            onClick={onGenerate}
            disabled={isGenerating}
            className={clsx(
              'text-primary hover:text-primary-fixed font-body-sm text-body-sm hover:underline flex items-center gap-1 transition-colors',
              isGenerating && 'opacity-50 cursor-not-allowed'
            )}
          >
            <span className="material-symbols-outlined text-[15px]">auto_awesome</span>
            {isGenerating ? 'Generating...' : 'Generate'}
          </button>
        )}
      </div>
      <Textarea
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Paste the job description here to benchmark candidates against..."
        rows={6}
        disabled={isGenerating}
        aria-label="Job Description"
      />
    </div>
  );
};