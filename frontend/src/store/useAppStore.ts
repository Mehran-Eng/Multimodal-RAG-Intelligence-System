import { create } from 'zustand';
import type { User } from '../types';

interface AppState {
  user: User | null;
  token: string | null;
  selectedDocs: number[];
  
  setUser: (user: User | null, token?: string | null) => void;
  logout: () => void;
  toggleDocSelection: (docId: number) => void;
  selectAllDocs: (docIds: number[]) => void;
  clearSelectedDocs: () => void;
}

export const useAppStore = create<AppState>((set) => ({
  user: null,
  token: localStorage.getItem('token'),
  selectedDocs: [],

  setUser: (user, token) => {
    if (token !== undefined) {
      if (token) {
        localStorage.setItem('token', token);
      } else {
        localStorage.removeItem('token');
      }
      set({ user, token });
    } else {
      set({ user });
    }
  },

  logout: () => {
    localStorage.removeItem('token');
    set({ user: null, token: null, selectedDocs: [] });
  },

  toggleDocSelection: (docId) => set((state) => {
    const isSelected = state.selectedDocs.includes(docId);
    if (isSelected) {
      return { selectedDocs: state.selectedDocs.filter(id => id !== docId) };
    } else {
      return { selectedDocs: [...state.selectedDocs, docId] };
    }
  }),

  selectAllDocs: (docIds) => set({ selectedDocs: docIds }),
  
  clearSelectedDocs: () => set({ selectedDocs: [] }),
}));
