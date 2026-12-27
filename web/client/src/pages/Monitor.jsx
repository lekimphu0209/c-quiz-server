import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Users, Crown, Timer, CheckCircle2, CircleDot, StopCircle, Loader2, Eye,
} from 'lucide-react';
import { net } from '../net';
import useAppStore from '../store';
import { buildCmd, parseErr } from '../proto';
import { useNetHandlers } from '../hooks';
import { Card, Button, Badge } from '../components/ui';
import { clsx } from 'clsx';
import { toast } from 'sonner';

function fmtClock(totalSec) {
  const s = Math.max(0, totalSec);
  const mm = Math.floor(s / 60);
  const ss = s % 60;
  return `${String(mm).padStart(2, '0')}:${String(ss).padStart(2, '0')}`;
}

export default function MonitorPage() {
  const navigate = useNavigate();
  const { token, username, roomName, monitor, setResult, clearRoom, setMonitor } = useAppStore();
  const [submitted, setSubmitted] = useState(() => new Set());
  const [remaining, setRemaining] = useState(monitor ? monitor.sec : 0);
  const [ending, setEnding] = useState(false);
  const [finishing, setFinishing] = useState(false);
  const fetchingResult = useRef(false);

  useEffect(() => {
    // leaving for /result also nulls the monitor state — the ref guard stops the
    // redirect-to-lobby effect from racing and overriding the result navigation
    if (!monitor && !fetchingResult.current) navigate('/rooms', { replace: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [monitor]);

  // countdown derived from the local start timestamp (same approximation as Exam page)
  useEffect(() => {
    if (!monitor) return undefined;
    const endAt = monitor.startedAtMs + monitor.sec * 1000;
    const tick = () => setRemaining(Math.max(0, Math.round((endAt - Date.now()) / 1000)));
    tick();
    const t = setInterval(tick, 1000);
    return () => clearInterval(t);
  }, [monitor]);

  const fetchResults = () => {
    if (fetchingResult.current) return;
    fetchingResult.current = true;
    setFinishing(true);
        net.request('ROOM_RESULT', buildCmd('ROOM_RESULT', token, monitor.rid));
  };

  useNetHandlers({
    onResponse: (payload, cmd) => {
      if (payload.startsWith('ERR|')) {
        setEnding(false);
        fetchingResult.current = false;
        setFinishing(false);
        toast.error(parseErr(payload).message);
        return;
      }
      if (cmd === 'END_ROOM' && payload.startsWith('OK')) {
        toast.success('Đã kết thúc phòng thi. Đang tổng kết kết quả…');
        // finalize broadcast triggers ROOM_FINISHED which loads the leaderboard
      } else if (cmd === 'ROOM_RESULT' && payload.startsWith('OK|')) {
        const parts = payload.split('|');
        const total = parseInt(parts[1], 10) || 0;
        const rows = [];
        for (let i = 2; i < parts.length; i++) {
          const f = parts[i].split(':');
          if (f.length >= 4) {
            rows.push({ rank: parseInt(f[0], 10), username: f[1], score: parseInt(f[2], 10), ts: parseInt(f[3], 10) });
          }
        }
        setResult({ score: null, total, rank: '-', rid: monitor.rid, mode: 'room', rows, proctor: true });
        setMonitor(null);
        clearRoom();
        navigate('/result', { replace: true });
      }
    },
    onEvent: (payload) => {
      if (!monitor) return;
      const parts = payload.split('|');
      if (parts.length < 3) return;
      const evtType = parts[1];
      const evtRid = parseInt(parts[2], 10);
      if (evtRid !== monitor.rid) return;

      if (evtType === 'SUBMITTED' && parts.length >= 4) {
        const u = parts[3];
        setSubmitted((prev) => {
          if (prev.has(u)) return prev;
          const next = new Set(prev);
          next.add(u);
          return next;
        });
      } else if (evtType === 'ROOM_FINISHED') {
        fetchResults();
      }
    },
  });

  if (!monitor) return null;

  const endExam = () => {
    if (!window.confirm('Kết thúc phòng thi ngay bây giờ? Bài của tất cả thí sinh sẽ được nộp và chấm điểm.')) return;
    setEnding(true);
        net.request('END_ROOM', buildCmd('END_ROOM', token, monitor.rid));
  };

  const total = monitor.members.length;
  const done = monitor.members.filter((m) => submitted.has(m)).length;
  const pct = total > 0 ? Math.round((done / total) * 100) : 0;
  const timeDanger = remaining <= 60;

  return (
    <div className="min-h-screen bg-slate-100 dark:bg-slate-950 px-4 py-6 flex flex-col">
      <div className="max-w-4xl mx-auto w-full space-y-5 flex-1 flex flex-col">
        {/* Header */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-black text-slate-900 dark:text-white flex items-center gap-2">
              <Eye size={20} className="text-brand-600" /> Giám thị — {roomName || `Phòng #${monitor.rid}`}
            </h1>
            <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
              {monitor.n} câu hỏi • đang diễn ra
            </p>
          </div>
          <Badge tone="amber"><Crown size={12} className="fill-amber-400" /> {username}</Badge>
        </div>

        {/* Timer + progress */}
        <div className="grid sm:grid-cols-2 gap-4">
          <Card className="p-5 text-center">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-1">Thời gian còn lại</p>
            <p className={clsx(
              'text-4xl font-black tabular-nums',
              finishing ? 'text-slate-400' : timeDanger ? 'text-rose-600 dark:text-rose-400' : 'text-slate-900 dark:text-white'
            )}>
              {finishing ? '—:—' : (
                <>
                  <Timer size={22} className="inline -mt-2 mr-1 text-brand-500" />
                  {fmtClock(remaining)}
                </>
              )}
            </p>
            {finishing && <p className="text-xs text-slate-400 mt-1">Đang tổng kết…</p>}
          </Card>
          <Card className="p-5">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-2 text-center">Tiến độ nộp bài</p>
            <p className="text-3xl font-black text-center tabular-nums text-slate-900 dark:text-white mb-2">
              {done}<span className="text-slate-400 text-xl">/{total}</span>
            </p>
            <div className="h-2.5 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
              <div
                className="h-full rounded-full bg-gradient-to-r from-brand-500 to-emerald-500 transition-all duration-500"
                style={{ width: `${pct}%` }}
              />
            </div>
          </Card>
        </div>

        {/* Members — chiếm phần chiều cao còn lại, cuộn khi đông */}
        <Card className="p-5 flex-1 flex flex-col min-h-0">
          <h3 className="font-extrabold text-slate-900 dark:text-white mb-4 flex items-center gap-2">
            <Users size={17} className="text-brand-600" /> Thí sinh ({total})
          </h3>
          <ul className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2 overflow-y-auto content-start flex-1 min-h-0 pr-1">
            {monitor.members.map((m) => {
              const isDone = submitted.has(m);
              return (
                <li
                  key={m}
                  className={clsx(
                    'flex items-center gap-3 px-3.5 py-2.5 rounded-xl border transition-colors',
                    isDone
                      ? 'bg-emerald-50 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-800'
                      : 'bg-slate-50 dark:bg-slate-800/60 border-slate-200 dark:border-slate-700'
                  )}
                >
                  <div className={clsx(
                    'w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold text-white',
                    isDone ? 'bg-emerald-500' : 'bg-slate-400 dark:bg-slate-600'
                  )}>
                    {m[0]?.toUpperCase()}
                  </div>
                  <span className="font-semibold text-slate-800 dark:text-slate-100 truncate flex-1">{m}</span>
                  {isDone ? (
                    <span className="inline-flex items-center gap-1 text-xs font-bold text-emerald-600 dark:text-emerald-400">
                      <CheckCircle2 size={14} /> Đã nộp
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-xs font-medium text-slate-400">
                      <CircleDot size={13} className="animate-pulse" /> Đang làm
                    </span>
                  )}
                </li>
              );
            })}
          </ul>
        </Card>

        {/* Actions */}
        <div className="flex items-center justify-between gap-3 flex-wrap">
          <p className="text-xs text-slate-400">
            Phòng thi tự động kết thúc khi hết giờ hoặc khi tất cả thí sinh đã nộp bài.
          </p>
          <Button variant="danger" onClick={endExam} loading={ending} disabled={finishing}>
            <StopCircle size={16} /> Kết thúc thi sớm
          </Button>
        </div>
      </div>
      {finishing && (
        <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center z-50">
          <Card className="px-8 py-6 flex items-center gap-3">
            <Loader2 size={20} className="animate-spin text-brand-600" />
            <span className="font-bold text-slate-800 dark:text-slate-100">Đang chấm điểm và tổng kết…</span>
          </Card>
        </div>
      )}
    </div>
  );
}
