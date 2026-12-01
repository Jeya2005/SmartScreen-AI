import { useState, useRef, useCallback, type DragEvent, type ChangeEvent } from 'react';
import { clsx } from 'clsx';
import { Chip } from '../ui/Chip';
import { Textarea } from '../ui/Input';
import { Button } from '../ui/Button';
import type { UploadedFile } from '../../types';

interface ScreeningConfigPanelProps {
  uploadedFile: UploadedFile | null;
  onFileUpload: (file: File) => void;
  onFileRemove: () => void;
  jobDescription: string;
  onJobDescriptionChange: (jd: string) => void;
  acceptedExtensions?: string[];
  maxFileSizeBytes?: number;
  onScreen: () => void;
  isProcessing: boolean;
  canScreen: boolean;
  className?: string;
}

const DEFAULT_ACCEPTED_TYPES = ['.pdf', '.docx', '.txt', '.png', '.jpg', '.jpeg'];
const DEFAULT_MAX_FILE_SIZE = 16 * 1024 * 1024;

export const ScreeningConfigPanel = ({
  uploadedFile,
  onFileUpload,
  onFileRemove,
  jobDescription,
  onJobDescriptionChange,
  acceptedExtensions = DEFAULT_ACCEPTED_TYPES,
  maxFileSizeBytes = DEFAULT_MAX_FILE_SIZE,
  onScreen,
  isProcessing,
  canScreen,
  className,
}: ScreeningConfigPanelProps) => {
  const [isDragOver, setIsDragOver] = useState(false);
  const [fileError, setFileError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const dropzoneRef = useRef<HTMLDivElement>(null);

  const validateFile = (file: File): string | null => {
    const ext = '.' + file.name.split('.').pop()?.toLowerCase();
    if (!acceptedExtensions.includes(ext)) {
      return `File type ${ext} not supported. Accepted: ${acceptedExtensions.join(', ')}`;
    }
    if (file.size > maxFileSizeBytes) {
      return `File too large: ${(file.size / (1024 * 1024)).toFixed(2)} MB (max ${(maxFileSizeBytes / (1024 * 1024)).toFixed(0)} MB)`;
    }
    return null;
  };

  const handleFiles = useCallback(
    (files: FileList | File[]) => {
      const fileArray = Array.from(files);
      if (fileArray.length === 0) return;

      const file = fileArray[0];
      const error = validateFile(file);
      if (error) {
        setFileError(error);
        return;
      }

      setFileError(null);
      onFileUpload(file);
    },
    [onFileUpload, acceptedExtensions, maxFileSizeBytes]
  );

  const handleDragOver = useCallback((e: DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (!isProcessing) {
      setIsDragOver(true);
    }
  }, [isProcessing]);

  const handleDragLeave = useCallback((e: DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragOver(false);
  }, []);

  const handleDrop = useCallback(
    (e: DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setIsDragOver(false);
      if (!isProcessing && e.dataTransfer.files.length > 0) {
        handleFiles(e.dataTransfer.files);
      }
    },
    [isProcessing, handleFiles]
  );

  const handleFileSelect = useCallback(
    (e: ChangeEvent<HTMLInputElement>) => {
      if (e.target.files && e.target.files.length > 0) {
        handleFiles(e.target.files);
      }
      e.target.value = '';
    },
    [handleFiles]
  );

  const handleLoadSample = useCallback(() => {
    const sampleJD = 'Staff/Senior Fullstack Engineer capable of leading high-scale distributed systems, React 19 micro-frontends, GraphQL federation, and AWS serverless infrastructure.';
    onJobDescriptionChange(sampleJD);
  }, [onJobDescriptionChange]);

  const fileTypeChips = acceptedExtensions.map((item) => item.replace('.', '').toUpperCase());

  return (
    <div className={clsx('lg:col-span-4 sticky top-20 flex flex-col gap-4', className)}>
      <div className="bg-surface-container rounded-xl p-6 shadow-xl relative overflow-hidden">
        <div className="absolute -top-16 -right-16 w-44 h-44 bg-primary/10 rounded-full blur-3xl pointer-events-none" />

        {/* Header */}
        <div className="flex flex-col mb-6 relative">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[11px] uppercase tracking-widest text-primary">Inference Config</span>
            <span className="px-2 py-0.5 rounded bg-surface-container-high text-on-surface-variant font-label-sm text-label-sm">STEP 1 OF 2</span>
          </div>
          <h2 className="font-headline-md text-headline-md text-on-surface tracking-tight mt-1">New Screening</h2>
          <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">Upload a resume to begin real-time neural evaluation.</p>
        </div>

        {/* Drag & Drop Zone */}
        <div
          ref={dropzoneRef}
          className={clsx(
            'relative group bg-surface-container-lowest/80 rounded-xl p-6 flex flex-col items-center justify-center text-center cursor-pointer transition-all duration-300',
            isDragOver && 'bg-surface-container-low border-primary',
            isProcessing && 'opacity-50 pointer-events-none',
            uploadedFile && 'pointer-events-none'
          )}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          onKeyDown={(event) => {
            if (!isProcessing && !uploadedFile && (event.key === 'Enter' || event.key === ' ')) {
              event.preventDefault();
              fileInputRef.current?.click();
            }
          }}
          id="drop-zone"
          role="button"
          tabIndex={0}
          aria-label="Upload resume dropzone"
        >
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileSelect}
            accept={acceptedExtensions.join(',')}
            className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
            id="file-input"
            disabled={isProcessing || !!uploadedFile}
          />
          <div className={clsx('w-14 h-14 rounded-2xl bg-surface-container-high flex items-center justify-center mb-3 group-hover:scale-110 group-hover:bg-primary-container/20 transition-all duration-300', isDragOver && 'bg-primary-container/20')}>
            <span className="material-symbols-outlined text-primary text-[28px] group-hover:text-primary-fixed transition-colors">cloud_upload</span>
          </div>
          <p className="font-headline-sm text-headline-sm text-on-surface font-medium mb-1">Drop candidate dossier</p>
          <p className="font-body-sm text-body-sm text-on-surface-variant max-w-[200px] mb-4">Drag file directly or select via system dialog</p>

          {/* File tags */}
          <div className="flex items-center gap-1.5 mb-4">
            {fileTypeChips.map((type) => (
              <Chip key={type} variant="default" size="sm" className="text-[10px]">
                {type}
              </Chip>
            ))}
            <span className="text-outline font-label-sm text-label-sm">Max {(maxFileSizeBytes / (1024 * 1024)).toFixed(0)} MB</span>
          </div>

          <label htmlFor="file-input" className="px-4 py-2 rounded-lg bg-surface-container-high hover:bg-surface-bright text-on-surface font-label-md text-label-md transition-colors cursor-pointer flex items-center gap-1.5 shadow-sm">
            <span className="material-symbols-outlined text-[16px] text-primary">folder_open</span>
            Browse Files
          </label>

          {/* Uploaded file preview */}
          {uploadedFile && (
            <div className="mt-4 w-full flex items-center justify-between p-2 rounded-lg bg-surface-container text-left shadow-sm">
              <div className="flex items-center gap-2 min-w-0">
                <span className="material-symbols-outlined text-primary text-[18px] shrink-0">description</span>
                <div className="min-w-0 truncate">
                  <p className="font-label-md text-label-md text-on-surface truncate">{uploadedFile.file.name}</p>
                  <p className="font-label-sm text-label-sm text-on-surface-variant">{(uploadedFile.file.size / (1024 * 1024)).toFixed(1)} MB • Ready to upload</p>
                </div>
              </div>
              <button
                onClick={onFileRemove}
                className="text-primary hover:text-primary-fixed p-1 rounded transition-colors"
                aria-label="Remove file"
              >
                <span className="material-symbols-outlined text-[18px]">close</span>
              </button>
            </div>
          )}
        </div>

        {fileError && <p className="text-error text-sm" role="alert">{fileError}</p>}

        {/* Target Job Description Textarea */}
        <div className="flex flex-col gap-1.5">
          <div className="flex items-center justify-between">
            <label className="font-label-md text-label-md text-on-surface flex items-center gap-1">
              Target Job Description
              <span className="text-on-surface-variant text-label-sm font-normal">(Optional)</span>
            </label>
            <button type="button" className="font-mono text-[11px] text-primary hover:underline" onClick={handleLoadSample} disabled={isProcessing}>
              Load Sample
            </button>
          </div>
          <div className="relative">
            <Textarea
              value={jobDescription}
              onChange={(e) => onJobDescriptionChange(e.target.value)}
              placeholder="Paste the job description here for targeted matching..."
              rows={4}
              disabled={isProcessing}
              className="bg-surface-container-lowest rounded-lg p-3 font-body-sm text-body-sm text-on-surface placeholder:text-outline focus:outline-none focus:bg-surface-container-low transition-all resize-none shadow-inner"
            />
            <div className="absolute right-2 bottom-2 font-mono text-[10px] text-outline">{jobDescription.length} chars</div>
          </div>
        </div>

        {/* Primary Action Button */}
        <Button
          variant="primary"
          size="lg"
          onClick={onScreen}
          disabled={!canScreen || isProcessing}
          isLoading={isProcessing}
          leftIcon={<span className="material-symbols-outlined text-[20px]">analytics</span>}
          className="w-full bg-gradient-to-r from-primary-container via-primary to-secondary hover:brightness-110 active:scale-[0.99]"
        >
          Screen Resume
        </Button>

        <div className="flex items-center justify-center gap-1.5 text-on-surface-variant font-label-sm text-label-sm">
          <span className="w-1.5 h-1.5 rounded-full bg-secondary" />
          Processing time varies • Raw resume text is not returned by the screening API
        </div>
      </div>
    </div>
  );
};