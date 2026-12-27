import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Trophy, Medal, Home, History, RotateCcw, Loader2 } from 'lucide-react';
import { net } from '../net';
import useAppStore from '../store';
import { buildCmd, parseErr, fmtTime } from '../proto';
import { useNetHandlers } from '../hooks';
import { Card, Button, Badge, PageHeader } from '../components/ui';
import { clsx } from 'clsx';
import { toast } from 'sonner';

function ScoreRing({ score, total }) {
  const pct = total > 0 ? Math.round((score / total) * 100) : 0;
  const tone = pct >= 70 ? 'text-brand-600 dark:text-brand-400' : pct >= 50 ? 'text-slate-700 dark:text-slate-200' : 'text-rose-600 dark:text-rose-400';
  const ring = pct >= 70 ? 'stroke-brand-500' : pct >= 50 ? 'stroke-slate-400' : 'stroke-rose-500';
  const r = 52;
  const circ = 2 * Math.PI * r;
  const dash = (pct / 100) * circ;
  return (
    <div className="relative w-36 h-36 mx-auto">
      <svg viewBox="0 0 120 120" className="w-full h-full -rotate-90">
        <circle cx="60" cy="60" r={r} fill="none" strokeWidth="10" className="stroke-slate-200 dark:stroke-slate-700" />
        <circle
          cx="60" cy="60" r={r} fill="none" strokeWidth="10" strokeLinecap="round"
          className={ring}
          strokeDasharray={`${dash} ${circ - dash}`}
          style={{ transition: 'stroke-dasharray 0.8s ease-out' }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className={clsx('text-3xl font-black tabular-nums', tone)}>{(pct / 10).toFixed(1)}<span className="text-base font-bold text-slate-400 dark:text-slate-500">/10</span></span>
        <span className="text-xs text-slate-500 dark:text-slate-400 font-semibold">{score}/{total} câu</span>
      </div>
    </div>
  );
}

export default function ResultPage() {
  const navigate = useNavigate();
  const { token, lastResult, roomName, clearRoom, clearAuth } = useAppStore();
  const [rows, setRows] = useState(lastResult?.rows || null);
  const [loadingBoard, setLoadingBoard] = useState(false);

  useEffect(() => {
    if (!lastResult) navigate('/', { replace: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lastResult]);

  // Fetch leaderboard for room results
  useEffect(() => {
    if (!lastResult || lastResult.mode !== 'room' || rows) return;
    setLoadingBoard(true);
        net.request('ROOM_RESULT', buildCmd('ROOM_RESULT', token, lastResult.rid));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lastResult]);

  useNetHandlers({
    onResponse: (payload, cmd) => {
      setLoadingBoard(false);
      if (payload.startsWith('ERR|')) {
        toast.error(parseErr(payload).message);
        return;
      }
      if (cmd === 'ROOM_RESULT' && payload.startsWith('OK|')) {
        const parts = payload.split('|');
        const list = [];
        for (let i = 2; i < parts.length; i++) {
          const f = parts[i].split(':');
          if (f.length >= 4) {
            list.push({ rank: parseInt(f[0], 10), username: f[1], score: parseInt(f[2], 10), ts: parseInt(f[3], 10) });
          }
        }
        setRows(list);
      }
    },
    onEvent: () => {},
  });

  if (!lastResult) return null;

  const { score, total, rank, mode, rid } = lastResult;
  const isPractice = mode === 'practice';
  const isProctor = lastResult.proctor === true;

  const goHome = () => {
    clearRoom();
    navigate('/', { replace: true });
  };

  return (
    <div className="max-w-3xl mx-auto space-y-4">
      <PageHeader
        title={isPractice ? 'Kết quả luyện tập' : 'Kết quả bài thi'}
        subtitle={isPractice ? `Phòng luyện #${rid}` : roomName || `Phòng #${rid}`}
      />

      {/* Score card */}
      <Card className="p-8 text-center">
        <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-amber-100 dark:bg-amber-950 text-amber-600 dark:text-amber-400 mb-4">
          <Trophy size={26} />
        </div>
        {isProctor ? (
          <p className="text-sm text-slate-500 dark:text-slate-400 font-medium">Bạn là giám thị của phòng thi này — bảng xếp hạng bên dưới.</p>
        ) : (
          <ScoreRing score={score ?? 0} total={total ?? 0} />
        )}
        <div className="mt-4 flex items-center justify-center gap-3">
          {rank && rank !== '-' && (
            <Badge tone="amber" className="text-sm px-3 py-1">
              <Medal size={14} /> Hạng {rank}
            </Badge>
          )}
          <Badge tone={isPractice ? 'sky' : 'brand'}>{isPractice ? 'Luyện tập' : 'Thi phòng'}</Badge>
        </div>
      </Card>

      {/* Leaderboard */}
      {!isPractice && (
        <Card className="p-5">
          <h3 className="font-extrabold text-slate-900 dark:text-white mb-4 flex items-center gap-2">
            <Trophy size={18} className="text-amber-500" /> Bảng xếp hạng
          </h3>
          {loadingBoard && !rows ? (
            <div className="py-8 flex items-center justify-center text-slate-400">
              <Loader2 size={20} className="animate-spin mr-2" /> Đang tải bảng xếp hạng…
            </div>
          ) : rows && rows.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wide border-b border-slate-200 dark:border-slate-700">
                    <th className="pb-2 pr-4 w-12">Hạng</th>
                    <th className="pb-2 pr-4">Thí sinh</th>
                    <th className="pb-2 pr-4 text-right">Điểm</th>
                    <th className="pb-2 text-right">Thời gian nộp</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r) => {
                    const isMe = r.username === useAppStore.getState().username;
                    return (
                      <tr
                        key={r.rank}
                        className={clsx(
                          'border-b border-slate-100 dark:border-slate-800 last:border-0',
                          isMe && 'bg-brand-50/60 dark:bg-brand-950/30'
                        )}
                      >
                        <td className="py-2.5 pr-4">
                          <span className={clsx(
                            'inline-flex items-center justify-center w-7 h-7 rounded-lg text-xs font-extrabold',
                            r.rank === 1 ? 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300' :
                            r.rank === 2 ? 'bg-slate-200 text-slate-700 dark:bg-slate-700 dark:text-slate-200' :
                            r.rank === 3 ? 'bg-orange-100 text-orange-700 dark:bg-orange-950 dark:text-orange-300' :
                            'text-slate-500'
                          )}>
                            {r.rank}
                          </span>
                        </td>
                        <td className="py-2.5 pr-4 font-semibold text-slate-800 dark:text-slate-100">
                          {r.username}
                          {isMe && <span className="ml-2 text-[11px] text-brand-600 dark:text-brand-400 font-bold">(Bạn)</span>}
                        </td>
                        <td className="py-2.5 pr-4 text-right font-bold tabular-nums text-slate-900 dark:text-white">{r.score}/{total}</td>
                        <td className="py-2.5 text-right text-slate-500 dark:text-slate-400 text-xs">{fmtTime(r.ts)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-sm text-slate-500 dark:text-slate-400 py-4 text-center">Chưa có dữ liệu bảng xếp hạng.</p>
          )}
        </Card>
      )}

      {/* Actions */}
      <div className="flex flex-wrap justify-center gap-3">
        <Button onClick={goHome}><Home size={16} /> Về trang chủ</Button>
        <Button variant="secondary" onClick={() => navigate('/history')}>
          <History size={16} /> Xem lịch sử
        </Button>
        {isPractice && (
          <Button variant="secondary" onClick={() => navigate('/')}>
            <RotateCcw size={16} /> Luyện tiếp
          </Button>
        )}
      </div>
    </div>
  );
}
