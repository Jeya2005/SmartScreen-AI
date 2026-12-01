import { Card, CardHeader, CardContent } from '../ui/Card';
import { Chip } from '../ui/Chip';

export const AboutCard = () => {
  return (
    <Card padding="lg">
      <CardHeader>
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-secondary/10 flex items-center justify-center">
            <span className="material-symbols-outlined text-secondary text-[18px]">info</span>
          </div>
          <h2 className="font-headline-sm text-headline-sm text-on-surface font-semibold">About</h2>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-6">
          <div>
            <div className="flex items-center gap-3 mb-4">
              <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center">
                <span className="material-symbols-outlined text-primary text-[24px]">smart_screen</span>
              </div>
              <div>
                <h3 className="font-headline-md text-headline-md text-on-surface font-bold">SmartScreen AI</h3>
                <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">AI-Powered Resume Screening Platform</p>
              </div>
            </div>
            <p className="font-body-md text-body-md text-on-surface-variant leading-relaxed">
              SmartScreen AI is an intelligent resume screening platform that classifies resumes into job categories,
              extracts skill terms and compares them with terms extracted from job descriptions — all powered by a hybrid
              SBERT + TF-IDF ML pipeline.
            </p>
          </div>

          <div className="bg-surface-container-lowest/50 rounded-xl p-4 border border-outline-variant/50">
            <h4 className="font-label-md text-label-md text-on-surface font-semibold mb-3">Version Information</h4>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <p className="font-label-sm text-label-sm text-on-surface-variant mb-1">Frontend Version</p>
                <p className="font-mono text-sm text-on-surface font-medium">1.0.0</p>
              </div>
              <div>
                <p className="font-label-sm text-label-sm text-on-surface-variant mb-1">API Version</p>
                <p className="font-mono text-sm text-on-surface font-medium">1.0.0</p>
              </div>
              <div>
                <p className="font-label-sm text-label-sm text-on-surface-variant mb-1">ML Model</p>
                <p className="font-mono text-sm text-on-surface font-medium">all-MiniLM-L6-v2</p>
              </div>
            </div>
          </div>

          <div className="bg-surface-container-lowest/50 rounded-xl p-4 border border-outline-variant/50">
            <h4 className="font-label-md text-label-md text-on-surface font-semibold mb-3">Technology Stack</h4>
            <div className="flex flex-wrap gap-2">
              <Chip variant="primary" size="sm" icon={<span className="material-symbols-outlined text-[10px] mr-0.5">code</span>}>React 18</Chip>
              <Chip variant="primary" size="sm" icon={<span className="material-symbols-outlined text-[10px] mr-0.5">bolt</span>}>Vite</Chip>
              <Chip variant="primary" size="sm" icon={<span className="material-symbols-outlined text-[10px] mr-0.5">terminal</span>}>TypeScript</Chip>
              <Chip variant="secondary" size="sm" icon={<span className="material-symbols-outlined text-[10px] mr-0.5">cloud</span>}>FastAPI</Chip>
              <Chip variant="tertiary" size="sm" icon={<span className="material-symbols-outlined text-[10px] mr-0.5">memory</span>}>PyTorch</Chip>
              <Chip variant="tertiary" size="sm" icon={<span className="material-symbols-outlined text-[10px] mr-0.5">psychology</span>}>Sentence Transformers</Chip>
              <Chip variant="default" size="sm" icon={<span className="material-symbols-outlined text-[10px] mr-0.5">token</span>}>scikit-learn</Chip>
              <Chip variant="default" size="sm" icon={<span className="material-symbols-outlined text-[10px] mr-0.5">storage</span>}>Joblib</Chip>
            </div>
          </div>

          <div className="bg-surface-container-lowest/50 rounded-xl p-4 border border-outline-variant/50">
            <h4 className="font-label-md text-label-md text-on-surface font-semibold mb-3">Key Capabilities</h4>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div className="flex items-center gap-2">
                <span className="material-symbols-outlined text-primary text-[18px]">check_circle</span>
                <span className="font-body-sm text-on-surface">Multi-format parsing (PDF, DOCX, TXT, Images via OCR)</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="material-symbols-outlined text-primary text-[18px]">check_circle</span>
                <span className="font-body-sm text-on-surface">Hybrid SBERT + TF-IDF classification</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="material-symbols-outlined text-primary text-[18px]">check_circle</span>
                <span className="font-body-sm text-on-surface">JD matching with semantic similarity</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="material-symbols-outlined text-primary text-[18px]">check_circle</span>
                <span className="font-body-sm text-on-surface">Extracted JD/resume skill-term comparison</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="material-symbols-outlined text-primary text-[18px]">check_circle</span>
                <span className="font-body-sm text-on-surface">Heuristic model feature-term signals (not SHAP)</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="material-symbols-outlined text-primary text-[18px]">check_circle</span>
                <span className="font-body-sm text-on-surface">Batch processing (up to 50 files)</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="material-symbols-outlined text-primary text-[18px]">check_circle</span>
                <span className="font-body-sm text-on-surface">Real-time dashboard analytics</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="material-symbols-outlined text-primary text-[18px]">check_circle</span>
                <span className="font-body-sm text-on-surface">REST API for integration</span>
              </div>
            </div>
          </div>

          <div className="bg-surface-container-lowest/50 rounded-xl p-4 border border-outline-variant/50">
            <h4 className="font-label-md text-label-md text-on-surface font-semibold mb-3">Model Configuration</h4>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <p className="font-label-sm text-label-sm text-on-surface-variant mb-1">Embedding Model</p>
                <p className="font-mono text-sm text-on-surface font-medium">all-MiniLM-L6-v2</p>
              </div>
              <div>
                <p className="font-label-sm text-label-sm text-on-surface-variant mb-1">Embedding Dimension</p>
                <p className="font-mono text-sm text-on-surface font-medium">384</p>
              </div>
            </div>
          </div>
          <p className="font-body-sm text-on-surface-variant mt-3">
            Classifier probability outputs are not presented as calibrated hiring probabilities. Feature terms are heuristic signals, not SHAP explanations or causal evidence.
          </p>
        </div>
      </CardContent>
    </Card>
  );
};