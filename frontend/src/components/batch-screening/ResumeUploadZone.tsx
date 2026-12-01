import { useCallback, useRef, useState, type DragEvent, type ChangeEvent } from 'react';
import { clsx } from 'clsx';
import { Chip } from '../ui/Chip';
import type { UploadedFile, UploadCapabilities } from '../../types';
import { formatFileSize } from '../../utils/formatters';


interface ResumeUploadZoneProps {
  format: 'multi-file' | 'zip';
  files: UploadedFile[];
  onFilesChange: (files: UploadedFile[]) => void;
  onRemoveFile: (id: string) => void;
  isProcessing?: boolean;
  capabilities?: UploadCapabilities;
  className?: string;
}

export const ResumeUploadZone = ({
  format,
  files,
  onFilesChange,
  onRemoveFile,
  isProcessing,
  capabilities,
  className,
}: ResumeUploadZoneProps) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const dropzoneRef = useRef<HTMLDivElement>(null);
  const [isDragOver, setIsDragOver] = useState(false);

  const acceptedTypes = format === 'zip'
    ? [capabilities?.zip_extension || '.zip']
    : (capabilities?.allowed_extensions || ['.pdf', '.docx', '.txt', '.png', '.jpg', '.jpeg']);
  const maxFileSize = format === 'zip'
    ? (capabilities?.max_zip_bytes || 100 * 1024 * 1024)
    : (capabilities?.max_file_size_bytes || 16 * 1024 * 1024);
  const maxFiles = capabilities?.max_batch_files || 50;

  const validateFile = useCallback(
    (file: File): string | null => {
      const ext = '.' + file.name.split('.').pop()?.toLowerCase();
      if (!acceptedTypes.includes(ext)) {
        return `File type ${ext} not supported. Accepted: ${acceptedTypes.join(', ')}`;
      }
      if (file.size > maxFileSize) {
        return `File too large: ${formatFileSize(file.size)} (max ${formatFileSize(maxFileSize)})`;
      }
      return null;
    },
    [acceptedTypes, maxFileSize]
  );

  const handleFiles = useCallback(
    (newFiles: FileList | File[]) => {
      const fileArray = Array.from(newFiles);
      const newUploadedFiles: UploadedFile[] = fileArray.map((file, index) => ({
        file,
        id: `${file.name}-${Date.now()}-${index}-${Math.random().toString(36).slice(2, 8)}`,
        status: 'pending',
      }));
      newUploadedFiles.forEach((item) => {
        const validationError = validateFile(item.file);
        if (validationError) { item.status = 'error'; item.error = validationError; }
      });

      if (format === 'zip') {
        if (newUploadedFiles.length > 1) {
          newUploadedFiles.slice(1).forEach((item) => { item.status = 'error'; item.error = 'Only one ZIP archive can be submitted at a time.'; });
        }
        onFilesChange(newUploadedFiles);
        return;
      }

      const combined = [...files, ...newUploadedFiles];
      const batchBytes = combined.reduce((total, item) => total + (item.status === 'error' ? 0 : item.file.size), 0);
      if (batchBytes > (capabilities?.max_batch_total_bytes || 100 * 1024 * 1024)) {
        for (const item of newUploadedFiles) {
          if (item.status !== 'error') { item.status = 'error'; item.error = 'Adding this file would exceed the batch upload size limit.'; }
        }
      }
      const existingCount = files.filter((item) => item.status !== 'error').length;
      let available = Math.max(0, maxFiles - existingCount);
      for (const item of newUploadedFiles) {
        if (item.status !== 'error') {
          if (available > 0) available -= 1;
          else { item.status = 'error'; item.error = `Maximum ${maxFiles} files per batch.`; }
        }
      }
      onFilesChange(combined);
    },
    [files, format, onFilesChange, validateFile, capabilities, maxFiles]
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

  const fileTypeChips = acceptedTypes.map((type) => type.replace('.', '').toUpperCase());

  return (
    <div className={clsx('flex flex-col gap-2', className)}>
      <label className="section-label">Upload Resumes</label>
      <div
        ref={dropzoneRef}
        className={clsx(
          'dropzone group',
          isDragOver && 'border-primary bg-surface-container/40',
          isProcessing && 'opacity-50 pointer-events-none'
        )}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onKeyDown={(event) => {
          if (!isProcessing && (event.key === 'Enter' || event.key === ' ')) {
            event.preventDefault();
            fileInputRef.current?.click();
          }
        }}
        role="button"
        tabIndex={0}
        aria-label="Upload resumes dropzone"
        aria-describedby="upload-instructions"
      >
        <input
          type="file"
          ref={fileInputRef}
          onChange={handleFileSelect}
          multiple={format === 'multi-file'}
          accept={acceptedTypes.join(',')}
          className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
          aria-hidden="true"
          disabled={isProcessing}
        />
        <div className={clsx('dropzone-icon', isDragOver && 'bg-primary text-on-primary')}>
          <span className="material-symbols-outlined text-[24px]">cloud_upload</span>
        </div>
        <span className="font-headline-sm text-[1rem] font-semibold text-on-surface mb-1">
          Drag & Drop files
        </span>
        <span className="font-body-sm text-body-sm text-on-surface-variant">
          or click to browse from local drive
        </span>
        <div id="upload-instructions" className="mt-4 flex gap-2 flex-wrap justify-center">
          {fileTypeChips.map((type) => (
            <Chip key={type} variant="default" size="sm">
              {type}
            </Chip>
          ))}
        </div>
        <p className="text-xs text-on-surface-variant mt-2 text-center">
          Max {formatFileSize(maxFileSize)} per {format === 'zip' ? 'ZIP archive' : 'resume'}
          {format === 'multi-file' ? ` · Up to ${maxFiles} files · ${formatFileSize(capabilities?.max_batch_total_bytes || 100 * 1024 * 1024)} total` : ''}
        </p>
      </div>
      {files.length > 0 && (
        <div className="space-y-2" role="list" aria-label="Uploaded files">
          {files.map((uploadedFile) => (
            <div
              key={uploadedFile.id}
              className={clsx(
                'flex items-center justify-between p-3 rounded-lg bg-surface-container-lowest border border-outline-variant/40',
                uploadedFile.status === 'error' && 'border-error/50'
              )}
              role="listitem"
            >
              <div className="flex items-center gap-3 flex-1 min-w-0">
                <span className="material-symbols-outlined text-primary/80 flex-shrink-0">
                  {uploadedFile.file.name.endsWith('.pdf')
                    ? 'picture_as_pdf'
                    : uploadedFile.file.name.endsWith('.docx')
                    ? 'description'
                    : uploadedFile.file.name.endsWith('.zip')
                    ? 'folder_zip'
                    : 'insert_drive_file'}
                </span>
                <div className="min-w-0">
                  <p className="font-body-sm text-body-sm text-on-surface truncate">
                    {uploadedFile.file.name}
                  </p>
                  <p className="font-body-sm text-[12px] text-on-surface-variant">
                    {formatFileSize(uploadedFile.file.size)}
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                {uploadedFile.status === 'error' && (
                  <Chip variant="error" size="sm">
                    Error
                  </Chip>
                )}
                {uploadedFile.status === 'complete' && (
                  <Chip variant="primary" size="sm">
                    Ready
                  </Chip>
                )}
                {!isProcessing && (
                  <button
                    onClick={() => onRemoveFile(uploadedFile.id)}
                    className="text-on-surface-variant hover:text-error p-1.5 rounded transition-colors"
                    aria-label={`Remove ${uploadedFile.file.name}`}
                    disabled={isProcessing}
                  >
                    <span className="material-symbols-outlined text-[18px]">close</span>
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};