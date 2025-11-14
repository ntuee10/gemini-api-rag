/**
 * Global State Management with Zustand
 * Manages authentication, chat, and UI state
 */

import { create } from 'zustand';
import { User, ChatResponse, UploadedFile } from '@/api/client';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  sources?: any[];
  timestamp: Date;
  was_gated?: boolean;
}

interface ChatState {
  messages: Message[];
  sessionId: string | null;
  mode: 'demo' | 'action';
  isLoading: boolean;
  addMessage: (message: Message) => void;
  setSessionId: (id: string) => void;
  setMode: (mode: 'demo' | 'action') => void;
  setLoading: (loading: boolean) => void;
  clearChat: () => void;
}

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  setUser: (user: User | null) => void;
  logout: () => void;
}

interface FileState {
  files: UploadedFile[];
  setFiles: (files: UploadedFile[]) => void;
  addFile: (file: UploadedFile) => void;
  removeFile: (id: number) => void;
}

interface UIState {
  isSidebarOpen: boolean;
  theme: 'light' | 'dark';
  toggleSidebar: () => void;
  setTheme: (theme: 'light' | 'dark') => void;
}

interface Store extends ChatState, AuthState, FileState, UIState {}

export const useStore = create<Store>((set) => ({
  // Chat state
  messages: [],
  sessionId: null,
  mode: 'action',
  isLoading: false,

  addMessage: (message) =>
    set((state) => ({
      messages: [...state.messages, message],
    })),

  setSessionId: (id) => set({ sessionId: id }),

  setMode: (mode) => set({ mode }),

  setLoading: (loading) => set({ isLoading: loading }),

  clearChat: () =>
    set({
      messages: [],
      sessionId: null,
    }),

  // Auth state
  user: null,
  isAuthenticated: false,

  setUser: (user) =>
    set({
      user,
      isAuthenticated: !!user,
    }),

  logout: () =>
    set({
      user: null,
      isAuthenticated: false,
    }),

  // File state
  files: [],

  setFiles: (files) => set({ files }),

  addFile: (file) =>
    set((state) => ({
      files: [...state.files, file],
    })),

  removeFile: (id) =>
    set((state) => ({
      files: state.files.filter((f) => f.id !== id),
    })),

  // UI state
  isSidebarOpen: true,
  theme: 'light',

  toggleSidebar: () =>
    set((state) => ({
      isSidebarOpen: !state.isSidebarOpen,
    })),

  setTheme: (theme) => set({ theme }),
}));
