/**
 * API Client for Enterprise RAG Chatbot
 * Handles all backend communication with type safety
 */

import axios, { AxiosInstance, AxiosError } from 'axios';

export interface User {
  id: number;
  email: string;
  username: string;
  full_name?: string;
  is_admin: boolean;
  is_active: boolean;
  created_at: string;
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  username: string;
  password: string;
  full_name?: string;
  is_admin?: boolean;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface ChatMessage {
  message: string;
  session_id?: string;
  mode: 'demo' | 'action';
}

export interface ChatSource {
  title: string;
  uri: string;
}

export interface ChatResponse {
  answer: string;
  sources?: ChatSource[];
  session_id: string;
  was_gated: boolean;
  gate_reason?: string;
  timestamp: string;
}

export interface UploadedFile {
  id: number;
  filename: string;
  original_filename: string;
  file_size: number;
  upload_date: string;
  gemini_file_id?: string;
}

export interface QALog {
  id: number;
  question: string;
  answer: string;
  sources?: string;
  mode: string;
  was_gated: boolean;
  timestamp: string;
  feedback_rating?: number;
}

export interface PodcastQuestion {
  id: number;
  question: string;
  answer: string;
  audio_file_path?: string;
  duration_seconds?: number;
  is_suggested: boolean;
  play_count: number;
}

class APIClient {
  private client: AxiosInstance;
  private token: string | null = null;

  constructor(baseURL: string = '/api') {
    this.client = axios.create({
      baseURL,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Load token from localStorage
    this.token = localStorage.getItem('auth_token');
    if (this.token) {
      this.setAuthToken(this.token);
    }

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => {
        if (error.response?.status === 401) {
          // Unauthorized - clear token
          this.clearAuth();
          window.location.href = '/login';
        }
        return Promise.reject(error);
      }
    );
  }

  private setAuthToken(token: string) {
    this.token = token;
    this.client.defaults.headers.common['Authorization'] = `Bearer ${token}`;
    localStorage.setItem('auth_token', token);
  }

  private clearAuth() {
    this.token = null;
    delete this.client.defaults.headers.common['Authorization'];
    localStorage.removeItem('auth_token');
    localStorage.removeItem('user');
  }

  // ==================== Authentication ====================

  async login(credentials: LoginRequest): Promise<AuthResponse> {
    const response = await this.client.post<AuthResponse>('/auth/login', credentials);
    this.setAuthToken(response.data.access_token);
    localStorage.setItem('user', JSON.stringify(response.data.user));
    return response.data;
  }

  async register(userData: RegisterRequest): Promise<User> {
    const response = await this.client.post<User>('/auth/register', userData);
    return response.data;
  }

  async getCurrentUser(): Promise<User> {
    const response = await this.client.get<User>('/auth/me');
    return response.data;
  }

  logout() {
    this.clearAuth();
  }

  isAuthenticated(): boolean {
    return this.token !== null;
  }

  getCurrentUserFromStorage(): User | null {
    const userStr = localStorage.getItem('user');
    return userStr ? JSON.parse(userStr) : null;
  }

  // ==================== Chat ====================

  async sendMessage(message: ChatMessage): Promise<ChatResponse> {
    const response = await this.client.post<ChatResponse>('/chat', message);
    return response.data;
  }

  async generatePodcast(message: ChatMessage, style: string = 'conversational'): Promise<any> {
    const response = await this.client.post('/chat/podcast', message, {
      params: { style },
    });
    return response.data;
  }

  async startInteractivePodcast(question: string): Promise<any> {
    const response = await this.client.post('/podcasts/interactive/start', null, {
      params: { question },
    });
    return response.data;
  }

  async addPodcastFollowUp(sessionId: string, question: string): Promise<any> {
    const response = await this.client.post(
      `/podcasts/interactive/${sessionId}/follow-up`,
      null,
      { params: { question } }
    );
    return response.data;
  }

  // ==================== Files (Admin) ====================

  async listFiles(): Promise<UploadedFile[]> {
    const response = await this.client.get<UploadedFile[]>('/files');
    return response.data;
  }

  async uploadFile(file: File, description?: string): Promise<UploadedFile> {
    const formData = new FormData();
    formData.append('file', file);
    if (description) {
      formData.append('description', description);
    }

    const response = await this.client.post<UploadedFile>('/files/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  }

  async deleteFile(fileId: number): Promise<void> {
    await this.client.delete(`/files/${fileId}`);
  }

  async retrainSystem(): Promise<any> {
    const response = await this.client.post('/admin/retrain');
    return response.data;
  }

  // ==================== Analytics (Admin) ====================

  async getQALogs(limit: number = 100): Promise<QALog[]> {
    const response = await this.client.get<QALog[]>('/qa-logs', {
      params: { limit },
    });
    return response.data;
  }

  async submitFeedback(logId: number, rating: number): Promise<void> {
    await this.client.post(`/qa-logs/${logId}/feedback`, null, {
      params: { rating },
    });
  }

  // ==================== Podcasts ====================

  async getSuggestedPodcasts(): Promise<PodcastQuestion[]> {
    const response = await this.client.get<PodcastQuestion[]>('/podcasts/suggested');
    return response.data;
  }
}

// Export singleton instance
export const apiClient = new APIClient();
