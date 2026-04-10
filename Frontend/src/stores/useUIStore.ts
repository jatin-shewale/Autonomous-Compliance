import { create } from 'zustand';

export type PageKey =
  | 'landing'
  | 'dashboard'
  | 'change'
  | 'impact'
  | 'reports'
  | 'audit'
  | 'settings'
  | 'chatbot';

interface UIState {
  activePage: PageKey;
  setActivePage: (page: PageKey) => void;
  isSidebarOpen: boolean;
  toggleSidebar: () => void;
  notifications: number;
  clearNotifications: () => void;
}

export const useUIStore = create<UIState>((set) => ({
  activePage: 'landing',
  setActivePage: (page) => set({ activePage: page }),
  isSidebarOpen: true,
  toggleSidebar: () => set((s) => ({ isSidebarOpen: !s.isSidebarOpen })),
  notifications: 3,
  clearNotifications: () => set({ notifications: 0 }),
}));
