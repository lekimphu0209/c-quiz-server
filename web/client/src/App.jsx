import { useEffect } from 'react';
import { Routes, Route, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { net } from './net';
import { buildCmd, parseQrec, blankAnswers } from './proto';
import useAppStore from './store';
import Layout from './components/Layout';
import LoginPage from './pages/Login';
import DashboardPage from './pages/Dashboard';
import LobbyPage from './pages/Lobby';
import WaitingPage from './pages/Waiting';
import ExamPage from './pages/Exam';
import MonitorPage from './pages/Monitor';
import ResultPage from './pages/Result';
import HistoryPage from './pages/History';
import AdminPage from './pages/Admin';
import DemoPage from './pages/Demo';
import GlobalBanner from './components/GlobalBanner';

function Protected({ children, adminOnly = false, userOnly = false }) {
  const { token, role } = useAppStore();
  const location = useLocation();
  if (!token) return <Navigate to="/login" state={{ from: location }} replace />;
  if (adminOnly && role !== 'admin') return <Navigate to="/" replace />;
  if (userOnly && role === 'admin') return <Navigate to="/" replace />;
  return children;
}

// Trang có sidebar
function WithLayout({ children }) {
  return <Layout>{children}</Layout>;
}

export default function App() {
  const setConn = useAppStore((s) => s.setConn);
  const setBanner = useAppStore((s) => s.setBanner);
  const clearAuth = useAppStore((s) => s.clearAuth);

  // Sau refresh: nếu còn token đã persist thì tự kết nối lại. Server hỗ trợ
  // re-attach bằng token trên phiên mới nên phiên đăng nhập được khôi phục
  // trong suốt ở command đầu tiên. Nếu còn bài thi dở thì khôi phục luôn.
  useEffect(() => {
    const { token, connHost, connPort } = useAppStore.getState();
    if (!token) return;
    net.enableReconnect();
    net.connect(connHost || undefined, connPort || undefined)
      .then(() => net.request('BOOT_RESUME', buildCmd('RESUME', token, 0)))
      .catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Khôi phục bài thi dở sau refresh: BOOT_RESUME OK -> vào lại phòng thi.
  // ERR|NO_RESUMABLE nghĩa là không có bài dở — bỏ qua, vào dashboard bình thường.
  // Phải điều hướng mềm (react-router): hard reload sẽ xóa exam state trong RAM
  // rồi boot lại gửi BOOT_RESUME -> vòng lặp reload vô hạn.
  const navigate = useNavigate();
  useEffect(() => {
    const off = net.on('response', (payload, cmd) => {
      if (cmd !== 'BOOT_RESUME' || !payload.startsWith('OK|')) return;
      const parts = payload.split('|');
      if (parts.length < 6) return;
      const rid = parseInt(parts[2], 10);
      const n = parseInt(parts[3], 10);
      const secLeft = parseInt(parts[4], 10);
      const mask = parts[5] || '';
      const questions = parts.slice(6).map(parseQrec).filter(Boolean);
      if (!rid || !n || !questions.length) return;
      useAppStore.getState().setExam({
        rid, n, sec: secLeft, questions, answers: blankAnswers(n), mode: 'room', flags: [], mask, resumed: true,
      });
      navigate('/exam', { replace: true });
    });
    return off;
  }, [navigate]);

  // Wire net client state -> store; disconnect banner + session-expiry guard
  useEffect(() => {
    const offState = net.on('state', (s) => setConn(s));
    const offClosed = net.on('closed', () => {
      if (!useAppStore.getState().token) return;
      setBanner({ kind: 'warn', text: 'Mất kết nối tới máy chủ — đang thử kết nối lại…' });
    });
    const offResp = net.on('response', (payload) => {
      if (!payload.startsWith('ERR|NOT_AUTHENTICATED')) return;
      // Token hết hạn/bị thu hồi (logout nơi khác, server restart): kết thúc phiên
      net.clearQueue();
      net.disconnect();
      clearAuth();
      setBanner({ kind: 'error', text: 'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.' });
      window.location.assign('/login');
    });
    return () => { offState(); offClosed(); offResp(); };
  }, [setConn, setBanner, clearAuth]);

  // Persist dark preference
  const dark = useAppStore((s) => s.dark);
  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark);
    localStorage.setItem('cquiz-dark', dark ? '1' : '0');
  }, [dark]);

  return (
    <>
      <GlobalBanner />
      <Routes>
        <Route path="/login" element={<LoginPage />} />

        {/* Fullscreen — không sidebar (tập trung làm bài) */}
        <Route path="/exam" element={<Protected userOnly><ExamPage /></Protected>} />
        <Route path="/monitor" element={<Protected><MonitorPage /></Protected>} />
        <Route path="/demo" element={<DemoPage />} />

        {/* Có sidebar */}
        <Route path="/" element={<Protected><WithLayout><DashboardPage /></WithLayout></Protected>} />
        <Route path="/rooms" element={<Protected><WithLayout><LobbyPage /></WithLayout></Protected>} />
        <Route path="/waiting" element={<Protected><WithLayout><WaitingPage /></WithLayout></Protected>} />
        <Route path="/result" element={<Protected><WithLayout><ResultPage /></WithLayout></Protected>} />
        <Route path="/history" element={<Protected><WithLayout><HistoryPage /></WithLayout></Protected>} />
        <Route path="/admin" element={<Protected adminOnly><WithLayout><AdminPage /></WithLayout></Protected>} />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  );
}
