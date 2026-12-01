import axios, { type AxiosInstance, type AxiosError } from 'axios';
import type {
  ScreeningResponse,
  BatchScreeningResponse,
  DashboardStats,
  HistoryResponse,
  HealthResponse,
  ReloadResponse,
  AppConfig,
  RankingExplanationRequest,
  RankingExplanationResponse,
  UploadCapabilities,
} from '../types';

const defaultApiHost = typeof window !== 'undefined' && window.location.hostname === '127.0.0.1' ? '127.0.0.1' : 'localhost';
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || `http://${defaultApiHost}:8000`;
let csrfToken: string | null = null;

interface AuthStatusResponse { authentication_required: boolean; configured: boolean; }
interface AuthSessionResponse { authenticated: boolean; username: string; role: string; csrf_token: string; }
interface RetentionResponse { retention_days: number; automatic_cleanup: boolean; records: number; }

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
      timeout: 300000,
      withCredentials: true,
    });

    this.client.interceptors.request.use((config) => {
      const method = (config.method || 'get').toUpperCase();
      if (csrfToken && !['GET', 'HEAD', 'OPTIONS'].includes(method)) {
        config.headers.set('X-CSRF-Token', csrfToken);
      }
      return config;
    });

    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => {
        if (error.response) {
          const requestUrl = error.config?.url || '';
          const isAuthBootstrapRequest = requestUrl.endsWith('/auth/login') || requestUrl.endsWith('/auth/status') || requestUrl.endsWith('/auth/me');
          if (error.response.status === 401 && !isAuthBootstrapRequest) {
            csrfToken = null;
            if (typeof window !== 'undefined') {
              window.dispatchEvent(new Event('smartscreen:session-expired'));
            }
          }
          const message = (error.response.data as { detail?: string })?.detail || error.message;
          return Promise.reject(new Error(message));
        }
        return Promise.reject(error);
      }
    );
  }

  setCsrfToken(token: string | null): void {
    csrfToken = token;
  }

  clearCsrfToken(): void {
    csrfToken = null;
  }

  async getAuthStatus(): Promise<AuthStatusResponse> {
    const response = await this.client.get<AuthStatusResponse>('/auth/status');
    return response.data;
  }

  async getCurrentUser(): Promise<AuthSessionResponse> {
    const response = await this.client.get<AuthSessionResponse>('/auth/me');
    this.setCsrfToken(response.data.csrf_token);
    return response.data;
  }

  async login(username: string, password: string): Promise<AuthSessionResponse> {
    const response = await this.client.post<AuthSessionResponse>('/auth/login', { username, password });
    this.setCsrfToken(response.data.csrf_token);
    return response.data;
  }

  async logout(): Promise<void> {
    await this.client.post('/auth/logout');
  }

  async getHistoryRetention(): Promise<RetentionResponse> {
    const response = await this.client.get<RetentionResponse>('/dashboard/retention');
    return response.data;
  }

  async deleteHistory(): Promise<{ deleted: number; message: string }> {
    const response = await this.client.delete<{ deleted: number; message: string }>('/dashboard/history', { data: { confirm: true } });
    return response.data;
  }

  async healthCheck(): Promise<HealthResponse> {
    const response = await this.client.get<HealthResponse>('/health');
    return response.data;
  }

  async reloadModel(): Promise<ReloadResponse> {
    const response = await this.client.post<ReloadResponse>('/model/reload');
    return response.data;
  }

  async screenSingleResume(file: File, jd?: string): Promise<ScreeningResponse> {
    const formData = new FormData();
    formData.append('file', file);
    if (jd) {
      formData.append('jd', jd);
    }

    const response = await this.client.post<ScreeningResponse>('/screen/resume', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  }

  async screenBatchResumes(files: File[], jd?: string): Promise<BatchScreeningResponse> {
    const formData = new FormData();
    files.forEach((file) => {
      formData.append('files', file);
    });
    if (jd) {
      formData.append('jd', jd);
    }

    const response = await this.client.post<BatchScreeningResponse>('/screen/batch', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  }

  async screenBatchZip(zipFile: File, jd?: string): Promise<BatchScreeningResponse> {
    const formData = new FormData();
    formData.append('zip_file', zipFile);
    if (jd) {
      formData.append('jd', jd);
    }

    const response = await this.client.post<BatchScreeningResponse>('/screen/batch-zip', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  }

  async explainRanking(request: RankingExplanationRequest): Promise<RankingExplanationResponse> {
    const response = await this.client.post<RankingExplanationResponse>('/screen/rank-explanation', request);
    return response.data;
  }

  async getDashboardStats(): Promise<DashboardStats> {
    const response = await this.client.get<DashboardStats>('/dashboard/stats');
    return response.data;
  }

  async getHistory(page = 1, pageSize = 20): Promise<HistoryResponse> {
    const response = await this.client.get<HistoryResponse>('/dashboard/history', {
      params: { page, page_size: pageSize },
    });
    return response.data;
  }

  async getConfig(): Promise<AppConfig> {
    const response = await this.client.get<AppConfig>('/config');
    return response.data;
  }

  async getCapabilities(): Promise<UploadCapabilities> {
    const response = await this.client.get<UploadCapabilities>('/config/capabilities');
    return response.data;
  }
}

export const apiClient = new ApiClient();