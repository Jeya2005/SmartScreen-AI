import { useState, useCallback, useEffect } from 'react';
import { BatchConfigPanel } from './BatchConfigPanel';
import { BatchResultsPanel } from './BatchResultsPanel';
import { apiClient } from '../../api/client';
import type { UploadedFile, ScreeningResponse, BatchScreeningResponse, UploadCapabilities } from '../../types';

const rejectedResult = (file: UploadedFile): ScreeningResponse => ({
  predicted_category: 'N/A',
  confidence: 0,
  classifier_confidence: 0,
  jd_match_score: 0,
  jd_semantic_similarity: null,
  skills: {},
  matched_skills: [],
  missing_skills: [],
  explanation: [],
  experience: { level: 'unknown', raw_matches: [], details: [] },
  education: [],
  filename: file.file.name,
  error: file.error || 'File was not submitted for processing.',
  error_code: 'client_validation',
});

const escapeCsv = (value: unknown) => `"${String(value ?? '').replace(/"/g, '""')}"`;

export const BatchScreeningPage = () => {
  const [inputFormat, setInputFormat] = useState<'multi-file' | 'zip'>('multi-file');
  const [files, setFiles] = useState<UploadedFile[]>([]);
  const [jobDescription, setJobDescription] = useState('');
  const [results, setResults] = useState<ScreeningResponse[]>([]);
  const [capabilities, setCapabilities] = useState<UploadCapabilities | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isExporting, setIsExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sortBy, setSortBy] = useState<'rank' | 'jd_semantic_similarity' | 'name'>('rank');

  useEffect(() => {
    let active = true;
    apiClient.getCapabilities()
      .then((value) => { if (active) setCapabilities(value); })
      .catch((err) => { if (active) setError(err instanceof Error ? err.message : 'Could not load upload capabilities'); });
    return () => { active = false; };
  }, []);

  const validFiles = files.filter((file) => file.status !== 'error');
  const canScreen = validFiles.length > 0 && !isProcessing;

  const handleFilesChange = useCallback((newFiles: UploadedFile[]) => setFiles(newFiles), []);
  const handleInputFormatChange = useCallback((nextFormat: 'multi-file' | 'zip') => {
    if (nextFormat !== inputFormat) {
      setFiles([]);
      setResults([]);
      setError(null);
      setInputFormat(nextFormat);
    }
  }, [inputFormat]);
  const handleRemoveFile = useCallback((id: string) => setFiles((previous) => previous.filter((file) => file.id !== id)), []);

  const handleScreenAll = useCallback(async () => {
    const submittedFiles = files.filter((file) => file.status !== 'error');
    const rejectedFiles = files.filter((file) => file.status === 'error');
    if (submittedFiles.length === 0) return;
    setIsProcessing(true);
    setError(null);
    try {
      let response: BatchScreeningResponse;
      if (inputFormat === 'zip') {
        response = await apiClient.screenBatchZip(submittedFiles[0].file, jobDescription || undefined);
      } else {
        response = await apiClient.screenBatchResumes(submittedFiles.map((file) => file.file), jobDescription || undefined);
      }
      setResults([...response.results, ...rejectedFiles.map(rejectedResult)]);
      if (inputFormat === 'zip') {
        const archiveId = submittedFiles[0]?.id;
        setFiles((previous) => previous.map((file) => file.id === archiveId
          ? { ...file, status: 'complete', error: undefined }
          : file));
      } else {
        const outcomesBySourceIndex = new Map<number, ScreeningResponse>();
        const outcomesByFilename = new Map<string, ScreeningResponse[]>();
        for (const outcome of response.results) {
          if (typeof outcome.source_index === 'number') {
            outcomesBySourceIndex.set(outcome.source_index, outcome);
          }
          if (typeof outcome.source_index !== 'number') {
            const filename = outcome.filename || '';
            const queue = outcomesByFilename.get(filename) || [];
            queue.push(outcome);
            outcomesByFilename.set(filename, queue);
          }
        }
        const submittedIndexById = new Map<string, number>(submittedFiles.map((file, index) => [file.id, index] as const));
        setFiles((previous) => {
          // Pure updater: React StrictMode may invoke this more than once.
          const consumedByFilename = new Map<string, number>();
          return previous.map((file) => {
            if (file.status === 'error') return file;
            const submittedIndex = submittedIndexById.get(file.id);
            const indexedOutcome = submittedIndex === undefined
              ? undefined
              : outcomesBySourceIndex.get(submittedIndex);
            let outcome = indexedOutcome;
            if (!outcome) {
              const filename = file.file.name;
              const queue = outcomesByFilename.get(filename) || [];
              const consumed = consumedByFilename.get(filename) || 0;
              outcome = queue[consumed];
              consumedByFilename.set(filename, consumed + 1);
            }
            if (!outcome) return { ...file, status: 'error', error: 'The server returned no outcome for this file.' };
            return outcome.error
              ? { ...file, status: 'error', error: outcome.error }
              : { ...file, status: 'complete', error: undefined };
          });
        });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Batch screening failed');
      // Keep every submitted and client-rejected file visible when the whole
      // request fails; do not leave the user with an incomplete batch summary.
      const message = err instanceof Error ? err.message : 'Batch screening failed';
      const submittedFailures = submittedFiles.map((file) => rejectedResult({
        ...file,
        status: 'error',
        error: message,
      }));
      setFiles((previous) => previous.map((file) => file.status === 'error'
        ? file
        : { ...file, status: 'error', error: message }));
      setResults([...submittedFailures, ...rejectedFiles.map(rejectedResult)]);
    } finally {
      setIsProcessing(false);
    }
  }, [files, inputFormat, jobDescription]);

  const handleExport = useCallback(async () => {
    if (results.length === 0) return;
    setIsExporting(true);
    try {
      const headers = ['Rank', 'Candidate', 'File Name', 'Category', 'Classifier confidence (%)', 'JD semantic similarity (%)', 'Outcome', 'Error'];
      const rows = results.map((result) => [
        result.rank ?? '', result.name || 'Unknown', result.filename || '', result.predicted_category,
        result.classifier_confidence ?? result.confidence,
        result.jd_semantic_similarity ?? '', result.error ? 'failed' : 'processed', result.error || '',
      ]);
      const csv = [headers, ...rows].map((row) => row.map(escapeCsv).join(',')).join('\r\n');
      const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `batch-screening-results-${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not export results');
    } finally {
      setIsExporting(false);
    }
  }, [results]);

  const sortedResults = [...results].sort((a, b) => {
    if (sortBy === 'rank') return (a.rank ?? Number.MAX_SAFE_INTEGER) - (b.rank ?? Number.MAX_SAFE_INTEGER);
    if (sortBy === 'jd_semantic_similarity') return (b.jd_semantic_similarity ?? -1) - (a.jd_semantic_similarity ?? -1);
    return (a.name || a.filename || '').localeCompare(b.name || b.filename || '');
  });

  return (
    <div className="flex-1 flex flex-col md:flex-row gap-6">
      <BatchConfigPanel
        inputFormat={inputFormat} onInputFormatChange={handleInputFormatChange}
        files={files} onFilesChange={handleFilesChange} onRemoveFile={handleRemoveFile}
        jobDescription={jobDescription} onJobDescriptionChange={setJobDescription}
        onScreenAll={handleScreenAll} isProcessing={isProcessing} canScreen={canScreen}
        capabilities={capabilities || undefined}
      />
      <div className="flex-1 min-w-0">
        {isProcessing && <div className="mb-3 rounded-lg bg-surface-container p-3 text-sm text-on-surface-variant" role="status">Processing resumes. Progress is indeterminate until the server exposes a real operation-progress endpoint.</div>}
        <BatchResultsPanel
          results={sortedResults} sortBy={sortBy} onSortChange={setSortBy}
          onExport={handleExport} isExporting={isExporting}
        />
      </div>
      {error && (
        <div className="fixed bottom-4 right-4 z-50 p-4 rounded-lg bg-error/20 border border-error/50 text-error max-w-md shadow-xl" role="alert">
          <div className="flex items-center gap-2"><span className="material-symbols-outlined">error</span><span className="font-body-sm">{error}</span><button onClick={() => setError(null)} className="ml-auto" aria-label="Dismiss error"><span className="material-symbols-outlined">close</span></button></div>
        </div>
      )}
    </div>
  );
};
