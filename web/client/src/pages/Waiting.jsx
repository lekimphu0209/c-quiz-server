import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Users, Crown, Play, LogOut, Loader2, UserPlus, Eye, Swords,
} from 'lucide-react';
import { net } from '../net';
import useAppStore from '../store';
import { buildCmd, parseErr, parseQrec, blankAnswers, DIFF_LABELS, fmtDuration } from '../proto';
import { useNetHandlers } from '../hooks';
import { Card, Button, Badge, PageHeader } from '../components/ui';
import { toast } from 'sonner';

export default function WaitingPage() {
  const navigate = useNavigate();
  const { token, username, role, roomId, roomName, roomOwner, roomMeta, clearRoom, setExam, setMonitor, setRoom } = useAppStore();
  const [members, setMembers] = useState(roomMeta?.members || []);
  const [busy, setBusy] = useState(false);

  const isOwner = username === roomOwner;
  const isMember = members.includes(username);
  const meta = roomMeta || {};

  useEffect(() => {
    if (!roomId) navigate('/rooms', { replace: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [roomId]);

  const startExamPayload = (parts) => {
    const rid = parseInt(parts[2], 10);
    const n = parseInt(parts[3], 10);
    const sec = parseInt(parts[4], 10);
    return { rid, n, sec, questions: parts.slice(5).map(parseQrec).filter(Boolean) };
  };

  useNetHandlers({
    onResponse: (payload, cmd) => {
      setBusy(false);
      if (payload.startsWith('ERR|')) {
        toast.error(parseErr(payload).message);
        return;
      }
      const parts = payload.split('|');

      if (cmd === 'LEAVE_ROOM' && parts[0] === 'OK') {
        clearRoom();
        navigate('/rooms', { replace: true });
      } else if (cmd === 'JOIN' && parts[0] === 'OK' && parts[1] === 'JOINED' && parts.length >= 9) {
        // owner joins their own room as a contestant
        const list = parts[8] ? parts[8].split(',') : [];
        setMembers(list);
        setRoom({ roomMeta: { ...meta, members: list } });
        toast.success('Bạn đã tham gia phòng với vai trò thí sinh.');
      } else if (cmd === 'START_ROOM' && parts[0] === 'OK' && parts[1] === 'STARTED' && parts.length >= 6) {
        const examData = startExamPayload(parts);
        if (members.includes(username)) {
          // owner is also a contestant — take the exam like everyone else
          setExam({ ...examData, answers: blankAnswers(examData.n), mode: 'room', flags: [] });
          navigate('/exam', { replace: true });
        } else {
          // pure proctor — open the monitoring console instead of the exam
          setMonitor({
            rid: examData.rid, n: examData.n, sec: examData.sec,
            members: [...members], startedAtMs: Date.now(),
          });
          navigate('/monitor', { replace: true });
        }
      }
    },
    onEvent: (payload) => {
      const parts = payload.split('|');
      if (parts.length < 3) return;
      const evtType = parts[1];
      const evtRid = parseInt(parts[2], 10);
      if (evtRid !== roomId) return;

      if (evtType === 'MEMBER_JOINED' && parts.length >= 4) {
        const u = parts[3];
        setMembers((m) => (m.includes(u) ? m : [...m, u]));
      } else if (evtType === 'MEMBER_LEFT' && parts.length >= 4) {
        const u = parts[3];
        setMembers((m) => m.filter((x) => x !== u));
      } else if (evtType === 'ROOM_CLOSED') {
        toast.info('Chủ phòng đã hủy phòng thi.');
        clearRoom();
        navigate('/rooms', { replace: true });
      } else if (evtType === 'EXAM' && parts.length >= 6) {
        const examData = startExamPayload(parts);
        setExam({ ...examData, answers: blankAnswers(examData.n), mode: 'room', flags: [] });
        navigate('/exam', { replace: true });
      }
    },
  });

  const leave = () => {
    const msg = isOwner
      ? 'Bạn là chủ phòng. Rời phòng sẽ HỦY phòng thi đối với mọi người. Bạn có chắc không?'
      : 'Bạn có chắc chắn muốn rời phòng thi này?';
    if (!window.confirm(msg)) return;
    setBusy(true);
        net.request('LEAVE_ROOM', buildCmd('LEAVE_ROOM', token, roomId));
  };

  const start = () => {
    if (members.length < 1) {
      toast.warning('Cần có ít nhất 1 thí sinh trong phòng để bắt đầu thi!');
      return;
    }
    setBusy(true);
        net.request('START_ROOM', buildCmd('START_ROOM', token, roomId));
  };

  const joinAsContestant = () => {
    setBusy(true);
        net.request('JOIN', buildCmd('JOIN', token, roomId));
  };

  if (!roomId) return null;

  return (
    <div className="max-w-3xl mx-auto space-y-4">
      <PageHeader
        title={roomName || `Phòng #${roomId}`}
        subtitle="Phòng chờ — chờ chủ phòng bắt đầu"
        actions={
          <Badge tone={isOwner ? 'amber' : 'brand'}>
            {isOwner ? <Crown size={12} className="fill-amber-400" /> : null}
            {isOwner ? (isMember ? 'Chủ phòng + Thí sinh' : 'Chủ phòng (giám thị)') : 'Thí sinh'}
          </Badge>
        }
      />

      {/* Room info */}
      <Card className="p-5">
        <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm text-slate-600 dark:text-slate-300">
          <span className="font-bold text-slate-900 dark:text-white">{meta.n || 20} câu hỏi</span>
          <span className="inline-flex items-center gap-1.5"><Play size={14} className="text-brand-500" /> {fmtDuration(meta.sec || 1800)}</span>
          <span>Độ khó: <b>{DIFF_LABELS[meta.diff] || meta.diff || 'Hỗn hợp'}</b></span>
          <span>Chủ phòng: <b>{roomOwner}</b></span>
        </div>
      </Card>

      {/* Members */}
      <Card className="p-5">
        <div className="flex items-center gap-2 mb-4">
          <Users size={18} className="text-brand-600" />
          <h3 className="font-extrabold text-slate-900 dark:text-white">
            Thí sinh trong phòng <span className="text-slate-400 font-semibold">({members.length}/50)</span>
          </h3>
        </div>
        {members.length === 0 ? (
          <p className="text-sm text-slate-500 dark:text-slate-400 py-3">
            Chưa có thí sinh nào. Chia sẻ tên phòng để người khác tham gia — cần ít nhất 1 thí sinh để bắt đầu.
          </p>
        ) : (
          <ul className="grid sm:grid-cols-2 gap-2">
            {members.map((m) => {
              const isMe = m === username;
              return (
                <li
                  key={m}
                  className="flex items-center gap-3 px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700"
                >
                  <div className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold text-white ${m === roomOwner ? 'bg-gradient-to-br from-amber-500 to-orange-500' : 'bg-brand-600'}`}>
                    {m === roomOwner ? <Crown size={14} /> : m[0]?.toUpperCase()}
                  </div>
                  <span className="font-semibold text-slate-800 dark:text-slate-100 truncate">{m}</span>
                  {isMe && <span className="text-xs text-slate-400">(Bạn)</span>}
                  {m === roomOwner && <Badge tone="amber" className="ml-auto">Chủ phòng</Badge>}
                </li>
              );
            })}
          </ul>
        )}
      </Card>

      {/* Proctor note */}
      {isOwner && !isMember && (
        <Card className="p-4 border-brand-200 dark:border-brand-800 bg-brand-50/50 dark:bg-brand-950/30">
          <p className="text-sm text-slate-600 dark:text-slate-300 flex items-start gap-2">
            <Eye size={16} className="text-brand-600 mt-0.5 shrink-0" />
            <span>
              Bạn đang ở vai trò <b>giám thị</b>: theo dõi tiến độ, quyết định bắt đầu/kết thúc và xem kết quả —
              không bắt buộc làm bài.{role !== 'admin' && <> Nếu muốn thi cùng, hãy bấm <b>Tham gia thi</b>.</>}
            </span>
          </p>
        </Card>
      )}

      {/* Actions */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Button variant="secondary" onClick={leave} disabled={busy}>
          <LogOut size={16} /> {isOwner ? 'Hủy phòng & rời' : 'Rời phòng'}
        </Button>
        <div className="flex items-center gap-3">
          {isOwner && !isMember && role !== 'admin' && (
            <Button variant="secondary" onClick={joinAsContestant} disabled={busy}>
              <Swords size={16} /> Tham gia thi
            </Button>
          )}
          {isOwner ? (
            <Button onClick={start} loading={busy} size="lg" disabled={members.length < 1}>
              <Play size={17} /> Bắt đầu thi
            </Button>
          ) : (
            <p className="text-sm text-slate-500 dark:text-slate-400 inline-flex items-center gap-1.5">
              <Loader2 size={15} className="animate-spin" /> Đang chờ chủ phòng bắt đầu…
            </p>
          )}
        </div>
      </div>
      {isOwner && members.length === 0 && (
        <p className="text-sm text-amber-600 dark:text-amber-400 flex items-center gap-1.5 justify-end">
          <UserPlus size={15} /> Cần ít nhất 1 thí sinh trong phòng để bắt đầu.
        </p>
      )}
    </div>
  );
}
