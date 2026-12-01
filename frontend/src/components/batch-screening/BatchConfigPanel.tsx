import { clsx } from 'clsx';
import { InputFormatSelector } from './InputFormatSelector';
import { ResumeUploadZone } from './ResumeUploadZone';
import { JobDescriptionSection } from './JobDescriptionSection';
import { Button } from '../ui/Button';
import type { UploadedFile, UploadCapabilities } from '../../types';

interface BatchConfigPanelProps {
  inputFormat: 'multi-file' | 'zip';
  onInputFormatChange: (format: 'multi-file' | 'zip') => void;
  files: UploadedFile[];
  onFilesChange: (files: UploadedFile[]) => void;
  onRemoveFile: (id: string) => void;
  jobDescription: string;
  onJobDescriptionChange: (jd: string) => void;
  onScreenAll: () => void;
  isProcessing: boolean;
  canScreen: boolean;
  capabilities?: UploadCapabilities;
  className?: string;
}

export const BatchConfigPanel = ({
  inputFormat,
  onInputFormatChange,
  files,
  onFilesChange,
  onRemoveFile,
  jobDescription,
  onJobDescriptionChange,
  onScreenAll,
  isProcessing,
  canScreen,
  capabilities,
  className,
}: BatchConfigPanelProps) => {
  return (
    <aside className={clsx('w-full md:w-[35%] max-w-sm md:max-w-md shrink-0 flex flex-col h-full card overflow-hidden z-10', className)}>
      <div className="panel-header">
        <h2 className="font-headline-sm text-[1.125rem] text-on-surface flex items-center gap-2.5 font-semibold">
          <span className="material-symbols-outlined text-primary text-[22px]">rule_settings</span>
          Batch Configuration
        </h2>
        <p className="font-body-sm text-body-sm text-on-surface-variant mt-1">
          Configure parameters for bulk resume screening.
        </p>
      </div>
      <div className="panel-body">
        <InputFormatSelector value={inputFormat} onChange={onInputFormatChange} />
        <ResumeUploadZone
          format={inputFormat}
          files={files}
          onFilesChange={onFilesChange}
          onRemoveFile={onRemoveFile}
          isProcessing={isProcessing}
          capabilities={capabilities}
        />
        <JobDescriptionSection
          value={jobDescription}
          onChange={onJobDescriptionChange}
          isGenerating={false}
        />
      </div>
      <div className="panel-footer">
        <Button
          variant="primary"
          size="lg"
          onClick={onScreenAll}
          disabled={!canScreen || isProcessing}
          isLoading={isProcessing}
          leftIcon={<span className="material-symbols-outlined">play_arrow</span>}
        >
          Screen All Candidates
        </Button>
      </div>
    </aside>
  );
};