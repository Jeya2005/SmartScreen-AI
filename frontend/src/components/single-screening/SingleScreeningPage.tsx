import { useState, useCallback, useEffect } from 'react';
import { ScreeningConfigPanel } from './ScreeningConfigPanel';
import { CandidateEvaluationPanel } from './CandidateEvaluationPanel';
import { apiClient } from '../../api/client';
import type { ScreeningResponse, UploadedFile, UploadCapabilities } from '../../types';

export const SingleScreeningPage = () => {
  const [uploadedFile, setUploadedFile] = useState<UploadedFile | null>(null);
  const [jobDescription, setJobDescription] = useState('');
  const [capabilities, setCapabilities] = useState<UploadCapabilities | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [screeningResult, setScreeningResult] = useState<ScreeningResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [processingTimeMs, setProcessingTimeMs] = useState<number | null>(null);

  useEffect(() => {
    let active = true;
    apiClient.getCapabilities()
      .then((value) => { if (active) setCapabilities(value); })
      .catch((err) => {
        if (active) setError(err instanceof Error ? `Could not load upload capabilities: ${err.message}` : 'Could not load upload capabilities');
      });
    return () => { active = false; };
  }, []);

  const canScreen = !!uploadedFile && !isProcessing;

  const handleFileUpload = useCallback((file: File) => {
    setUploadedFile({ id: `${file.name}-${Date.now()}`, file, status: 'pending' });
    setScreeningResult(null);
    setError(null);
    setProcessingTimeMs(null);
  }, []);

  const handleFileRemove = useCallback(() => {
    setUploadedFile(null);
    setScreeningResult(null);
    setProcessingTimeMs(null);
  }, []);

  const handleScreen = useCallback(async () => {
    if (!uploadedFile || isProcessing) return;
    setIsProcessing(true);
    setError(null);
    setProcessingTimeMs(null);
    const startedAt = performance.now();
    try {
      const result = await apiClient.screenSingleResume(uploadedFile.file, jobDescription || undefined);
      setProcessingTimeMs(Math.round(performance.now() - startedAt));
      setScreeningResult(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Screening failed');
    } finally {
      setIsProcessing(false);
    }
  }, [uploadedFile, jobDescription, isProcessing]);

  return (
    <div className="flex-1 flex flex-col gap-6">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <ScreeningConfigPanel
          uploadedFile={uploadedFile}
          onFileUpload={handleFileUpload}
          onFileRemove={handleFileRemove}
          jobDescription={jobDescription}
          onJobDescriptionChange={setJobDescription}
          acceptedExtensions={capabilities?.allowed_extensions}
          maxFileSizeBytes={capabilities?.max_file_size_bytes}
          onScreen={handleScreen}
          isProcessing={isProcessing}
          canScreen={canScreen}
        />
        {screeningResult ? (
          <CandidateEvaluationPanel result={screeningResult} processingTimeMs={processingTimeMs} />
        ) : (
          <div className="lg:col-span-8 flex flex-col gap-4">
            <div className="bg-surface-container rounded-xl p-6 shadow-xl relative overflow-hidden flex flex-col items-center justify-center min-h-[400px]">
              <div className="absolute top-0 right-0 w-96 h-96 bg-primary/5 rounded-full blur-3xl pointer-events-none" />
              <div className="flex flex-col items-center justify-center text-center relative">
                <div className="w-16 h-16 rounded-2xl bg-surface-container-high flex items-center justify-center mb-4">
                  <span className="material-symbols-outlined text-primary text-[32px]">description</span>
                </div>
                <h3 className="font-headline-md text-headline-md text-on-surface font-semibold mb-2">No Screening Results</h3>
                <p className="font-body-md text-body-md text-on-surface-variant max-w-md">Upload a resume and click "Screen Resume" to see extracted evidence and independent model outputs.</p>
              </div>
            </div>
          </div>
        )}
        {error && (
          <div className="fixed bottom-4 right-4 z-50 p-4 rounded-lg bg-error/20 border border-error/50 text-error max-w-md shadow-xl" role="alert">
            <div className="flex items-center gap-2">
              <span className="material-symbols-outlined">error</span>
              <span className="font-body-sm">{error}</span>
              <button onClick={() => setError(null)} className="ml-auto text-on-surface-variant hover:text-error" aria-label="Dismiss error">
                <span className="material-symbols-outlined">close</span>
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
