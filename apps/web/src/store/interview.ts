import { create } from 'zustand';
import { OrbState } from '@/components/ui/orb';

interface InterviewState {
  orbState: OrbState;
  setOrbState: (state: OrbState) => void;
}

export const useInterviewStore = create<InterviewState>((set) => ({
  orbState: 'idle',
  setOrbState: (state) => set({ orbState: state }),
}));
