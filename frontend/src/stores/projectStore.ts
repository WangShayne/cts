import { create } from 'zustand';
import type { Project } from '@/types';
import { projectAPI } from '@/services/api';

interface ProjectState {
  projects: Project[];
  currentProject: Project | null;
  total: number;
  loading: boolean;
  fetchProjects: (params?: Record<string, unknown>) => Promise<void>;
  setCurrentProject: (project: Project | null) => void;
  fetchProject: (id: number) => Promise<void>;
}

export const useProjectStore = create<ProjectState>((set) => ({
  projects: [],
  currentProject: null,
  total: 0,
  loading: false,

  fetchProjects: async (params) => {
    set({ loading: true });
    try {
      const res = await projectAPI.list(params as any);
      set({ projects: res.data.items, total: res.data.total, loading: false });
    } catch {
      set({ loading: false });
    }
  },

  setCurrentProject: (project) => set({ currentProject: project }),

  fetchProject: async (id) => {
    const res = await projectAPI.get(id);
    set({ currentProject: res.data });
  },
}));
