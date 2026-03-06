import { create } from 'zustand';
import type { User } from '@/types';
import { authAPI } from '@/services/api';

interface AuthState {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
  fetchUser: () => Promise<void>;
  setToken: (token: string) => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  token: localStorage.getItem('token'),
  loading: false,

  login: async (username: string, password: string) => {
    set({ loading: true });
    try {
      const res = await authAPI.login(username, password);
      const token = res.data.access_token;
      localStorage.setItem('token', token);
      set({ token });
      const userRes = await authAPI.getMe();
      set({ user: userRes.data, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  logout: () => {
    localStorage.removeItem('token');
    set({ user: null, token: null });
  },

  fetchUser: async () => {
    try {
      const res = await authAPI.getMe();
      set({ user: res.data });
    } catch {
      set({ user: null, token: null });
      localStorage.removeItem('token');
    }
  },

  setToken: (token: string) => {
    localStorage.setItem('token', token);
    set({ token });
  },
}));
