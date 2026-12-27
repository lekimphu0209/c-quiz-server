import { create } from 'zustand';
import { persist } from 'zustand/middleware';

// AppState — port of gui/state.py, plus UI-level flags.
// token/username/role (+ host/port) được persist để refresh trang không mất
// phiên; server hỗ trợ re-attach token trên kết nối mới. Mọi state còn lại
// (exam, room, monitor...) là volatile theo phiên kết nối nên giữ trong RAM.
const useAppStore = create(persist((set, get) => ({
  // auth
  token: '',
  username: '',
  role: 'user',

  // connection
  connState: 'disconnected', // disconnected | connecting | connected
  connHost: '', // '' = gateway dùng backend mặc định
  connPort: '',

  // room context
  roomId: null,
  roomName: '',
  roomOwner: '',
  roomMeta: {},

  // exam payload: { rid, n, sec, questions[], answers[], mode, flags[] }
  exam: null,

  // proctor monitor payload: { rid, n, sec, members[], startedAtMs }
  monitor: null,

  // last finished result
  lastResult: null,

  // ui
  dark: false,
  banner: null, // { kind: 'error'|'warn'|'info', text }

  setAuth: ({ token, username, role }) => set({ token, username, role }),
  clearAuth: () =>
    set({
      token: '', username: '', role: 'user',
      roomId: null, roomName: '', roomOwner: '', roomMeta: {},
      exam: null, lastResult: null,
    }),
  setConn: (connState, host, port) =>
    set({ connState, ...(host ? { connHost: host } : {}), ...(port ? { connPort: port } : {}) }),
  setRoom: (room) => set({ ...room }),
  clearRoom: () => set({ roomId: null, roomName: '', roomOwner: '', roomMeta: {} }),
  setExam: (exam) => set((s) => ({ exam: typeof exam === 'function' ? exam(s.exam) : exam })),
  setMonitor: (monitor) => set({ monitor }),
  setResult: (lastResult) => set({ lastResult }),
  toggleDark: () => set((s) => ({ dark: !s.dark })),
  setBanner: (banner) => set({ banner }),
}), {
  name: 'cquiz-auth',
  partialize: (s) => ({
    token: s.token,
    username: s.username,
    role: s.role,
    connHost: s.connHost,
    connPort: s.connPort,
  }),
}));

export default useAppStore;
