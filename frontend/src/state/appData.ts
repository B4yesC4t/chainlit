import { atom } from 'recoil';

// Todo item interface
export interface TodoItem {
  id: string;
  title: string;
  description?: string;
  completed: boolean;
  createdAt: string;
}

// Contact item interface (synced with backend extraction)
export interface ContactItem {
  id: string;
  name: string;
  phone?: string;
  email?: string;
  company?: string;
  title?: string;
  department?: string;
  address?: string;
  notes?: string;
}

// Schedule item interface (synced with backend extraction)
export interface ScheduleItem {
  id: string;
  title: string;
  startTime?: string;
  endTime?: string;
  location?: string;
  description?: string;
  participants?: string[];
  recurrence?: string;
  priority?: string;
  rawTimeText?: string;
}

// Todo list state
export const todoListState = atom<TodoItem[]>({
  key: 'todoListState',
  default: [],
  effects: [
    ({ onSet, setSelf }) => {
      // Load from localStorage on init
      const saved = localStorage.getItem('chainlit-todos');
      if (saved) {
        try {
          setSelf(JSON.parse(saved));
        } catch (e) {
          console.error('Failed to parse todos from localStorage', e);
        }
      }

      // Save to localStorage on change
      onSet((newValue) => {
        localStorage.setItem('chainlit-todos', JSON.stringify(newValue));
      });
    }
  ]
});

// Contact list state (synced with extraction)
export const contactListState = atom<ContactItem[]>({
  key: 'contactListState',
  default: [],
  effects: [
    ({ onSet, setSelf }) => {
      const saved = localStorage.getItem('chainlit-contacts');
      if (saved) {
        try {
          setSelf(JSON.parse(saved));
        } catch (e) {
          console.error('Failed to parse contacts from localStorage', e);
        }
      }

      onSet((newValue) => {
        localStorage.setItem('chainlit-contacts', JSON.stringify(newValue));
      });
    }
  ]
});

// Schedule list state (synced with extraction)
export const scheduleListState = atom<ScheduleItem[]>({
  key: 'scheduleListState',
  default: [],
  effects: [
    ({ onSet, setSelf }) => {
      const saved = localStorage.getItem('chainlit-schedules');
      if (saved) {
        try {
          setSelf(JSON.parse(saved));
        } catch (e) {
          console.error('Failed to parse schedules from localStorage', e);
        }
      }

      onSet((newValue) => {
        localStorage.setItem('chainlit-schedules', JSON.stringify(newValue));
      });
    }
  ]
});

// Helper to generate unique ID
export const generateId = () => {
  return `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
};
