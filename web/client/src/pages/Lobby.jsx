import { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  DoorOpen, Plus, Users, Clock, ListFilter, RefreshCw, Play, Trophy, Loader2, Search, ChevronDown, Eye,
} from 'lucide-react';
import { net } from '../net';
import useAppStore from '../store';
import { buildCmd, parseErr, unescapeField, DIFF_LABELS, TOPICS, fmtDuration, parseTopicReply, mergeTopicOptions, parseQrec, blankAnswers } from '../proto';
import { useNetHandlers } from '../hooks';
import { Card, Button, Modal, Field, Input, Select, Badge, StatusBadge, EmptyState, PageHeader } from '../components/ui';
import { toast } from 'sonner';

const FILTERS = [
  { key: 'ALL', label: 'Tất cả' },
  { key: 'WAITING', label: 'Đang chờ' },
  { key: 'RUNNING', label: 'Đang thi' },
  { key: 'FINISHED', label: 'Đã kết thúc' },
];

function CreateRoomModal({ open, onClose, onCreate, topicOptions = TOPICS }) {
  const [name, setName] = useState('');
  const [n, setN] = useState(20);
  const [minutes, setMinutes] = useState(30);
  const [diff, setDiff] = useState('mixed');
  const [topic, setTopic] = useState('all');
  const [err, setErr] = useState('');

  const submit = () => {
    const ni = parseInt(n, 10);
    const mi = parseInt(minutes, 10);
    if (!name.trim()) { setErr('Vui lòng nhập tên phòng.'); return; }
    if (!Number.isFinite(ni) || ni < 1 || ni > 100) { setErr('Số câu phải từ 1 đến 100.'); return; }
    if (!Number.isFinite(mi) || mi < 1 || mi > 240) { setErr('Thời gian phải từ 1 đến 240 phút.'); return; }
    onCreate(name.trim(), ni, mi * 60, diff, topic);
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Tạo phòng thi mới"
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>Hủy</Button>
          <Button onClick={submit}><Plus size={16} /> Tạo phòng</Button>
        </>
      }
    >
      <div className="space-y-4">
        {err && <div className="px-3.5 py-2.5 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm font-medium">{err}</div>}
        <Field label="Tên phòng">
          <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="VD: Thi giữa kỳ Toán" maxLength={50} />
        </Field>
        <div className="grid grid-cols-2 gap-4">
          <Field label="Số câu hỏi">
            <Input type="number" min={1} max={100} value={n} onChange={(e) => setN(e.target.value)} />
          </Field>
          <Field label="Thời gian (phút)">
            <Input type="number" min={1} max={240} value={minutes} onChange={(e) => setMinutes(e.target.value)} />
          </Field>
        </div>
        <Field label="Độ khó">
          <Select value={diff} onChange={(e) => setDiff(e.target.value)}>
            <option value="mixed">Hỗn hợp</option>
            <option value="easy">Dễ</option>
            <option value="medium">Trung bình</option>
            <option value="hard">Khó</option>
          </Select>
        </Field>
        <Field label="Chủ đề">
          <Select value={topic} onChange={(e) => setTopic(e.target.value)}>
            {topicOptions.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
          </Select>
        </Field>
      </div>
    </Modal>
  );
}

export default function LobbyPage() {
  const navigate = useNavigate();
  const { token, username, role, setRoom, setResult, setMonitor, setExam } = useAppStore();
  const [rooms, setRooms] = useState([]);
  const [filter, setFilter] = useState('ALL');
  const [search, setSearch] = useState('');
  const [showAll, setShowAll] = useState(false);
  const [loading, setLoading] = useState(true);
  const [createOpen, setCreateOpen] = useState(false);
  const [lastCreated, setLastCreated] = useState(null);
  const [topicOptions, setTopicOptions] = useState(TOPICS);
  const resultRidRef = useRef(null);

  const fetchRooms = useCallback(() => {
        net.request('LIST_ROOMS', buildCmd('LIST_ROOMS', token, filter));
  }, [token, filter]);

  useEffect(() => {
    fetchRooms();
    const t = setInterval(fetchRooms, 5000);
    return () => clearInterval(t);
  }, [fetchRooms]);

  useEffect(() => {
        net.request('TOPICS', buildCmd('TOPICS', token));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useNetHandlers({
    onResponse: (payload, cmd) => {
      if (payload.startsWith('ERR|')) {
        setLoading(false);
        toast.error(parseErr(payload).message);
        return;
      }
      const parts = payload.split('|');

      if (cmd === 'TOPICS' && parts[0] === 'OK') {
        setTopicOptions(mergeTopicOptions(parseTopicReply(payload)));
      } else if (cmd === 'LIST_ROOMS' && parts[0] === 'OK') {
        setLoading(false);
        const list = [];
        for (let i = 1; i < parts.length; i++) {
          const f = parts[i].split(':');
          if (f.length >= 7) {
            list.push({
              rid: parseInt(f[0], 10),
              name: unescapeField(f[1]),
              owner: f[2],
              status: f[3],
              n: parseInt(f[4], 10),
              sec: parseInt(f[5], 10),
              members: parseInt(f[6], 10),
            });
          }
        }
        setRooms(list);
      } else if (cmd === 'CREATE_ROOM' && parts[0] === 'OK' && parts.length >= 2) {
        const rid = parseInt(parts[1], 10);
        const c = lastCreated;
        setRoom({
          roomId: rid,
          roomName: c?.name || `Phòng #${rid}`,
          roomOwner: useAppStore.getState().username,
          roomMeta: { n: c?.n || 20, sec: c?.sec || 1800, diff: c?.diff || 'mixed', members: [] },
        });
        navigate('/waiting', { replace: true });
      } else if (cmd === 'JOIN' && parts[0] === 'OK' && parts[1] === 'JOINED' && parts.length >= 9) {
        const rid = parseInt(parts[2], 10);
        setRoom({
          roomId: rid,
          roomName: unescapeField(parts[3]),
          roomOwner: parts[4],
          roomMeta: {
            n: parts[5], sec: parts[6], diff: parts[7],
            members: parts[8] ? parts[8].split(',') : [],
          },
        });
        navigate('/waiting', { replace: true });
      } else if (cmd === 'ROOM_INFO' && parts[0] === 'OK' && parts.length >= 9) {
        // re-entering a room I own: waiting room as proctor, running room as monitor
        const rid = parseInt(parts[1], 10);
        const status = parts[4];
        const n = parseInt(parts[5], 10);
        const sec = parseInt(parts[6], 10);
        const startTs = parseInt(parts[8], 10) || 0;
        const memberList = parts[9] ? parts[9].split(',') : [];
        setRoom({
          roomId: rid,
          roomName: unescapeField(parts[2]),
          roomOwner: parts[3],
          roomMeta: { n, sec, diff: parts[7], members: memberList },
        });
        if (status === 'WAITING') {
          navigate('/waiting', { replace: true });
        } else if (status === 'RUNNING') {
          if (memberList.includes(username)) {
            // owner is also a contestant — resume the exam instead of proctoring
            net.request('RESUME', buildCmd('RESUME', token, rid));
          } else {
            setMonitor({ rid, n, sec, members: memberList, startedAtMs: startTs ? startTs * 1000 : Date.now() });
            navigate('/monitor', { replace: true });
          }
        } else {
          toast.info('Phòng này đã kết thúc.');
        }
      } else if (cmd === 'RESUME' && parts[0] === 'OK' && parts.length >= 6) {
        const rid = parseInt(parts[2], 10);
        const n = parseInt(parts[3], 10);
        const secLeft = parseInt(parts[4], 10);
        const mask = parts[5] || '';
        const questions = parts.slice(6).map(parseQrec).filter(Boolean);
        if (rid && n && questions.length) {
          setExam({ rid, n, sec: secLeft, questions, answers: blankAnswers(n), mode: 'room', flags: [], mask, resumed: true });
          navigate('/exam', { replace: true });
        }
      } else if (cmd === 'ROOM_RESULT' && parts[0] === 'OK') {
        const total = parseInt(parts[1], 10) || 0;
        let myScore = null;
        let myRank = '-';
        const rows = [];
        for (let i = 2; i < parts.length; i++) {
          const f = parts[i].split(':');
          if (f.length >= 4) {
            const row = { rank: parseInt(f[0], 10), username: f[1], score: parseInt(f[2], 10), ts: parseInt(f[3], 10) };
            rows.push(row);
            if (f[1] === username) { myScore = row.score; myRank = String(row.rank); }
          }
        }
        setResult({ score: myScore, total, rank: myRank, rid: resultRidRef.current, mode: 'room', rows });
        navigate('/result', { replace: true });
      }
    },
    onEvent: () => {},
  });

  const createRoom = (name, n, sec, diff, topic) => {
    setLastCreated({ name, n, sec, diff });
    setCreateOpen(false);
        net.request('CREATE_ROOM', buildCmd('CREATE_ROOM', token, name, n, sec, diff, topic));
  };

  const joinRoom = (rid) => {
        net.request('JOIN', buildCmd('JOIN', token, rid));
  };

  // owner re-entry path — admins cannot JOIN, and owners should manage rather than re-join
  const enterRoom = (rid) => {
        net.request('ROOM_INFO', buildCmd('ROOM_INFO', token, rid));
  };

  // tìm theo tên phòng / chủ phòng; đổi filter hoặc từ khóa thì thu gọn lại
  const q = search.trim().toLowerCase();
  const filteredRooms = q
    ? rooms.filter((r) => r.name.toLowerCase().includes(q) || (r.owner || '').toLowerCase().includes(q))
    : rooms;
  const PAGE_SIZE = 12;
  const visibleRooms = showAll ? filteredRooms : filteredRooms.slice(0, PAGE_SIZE);
  const hiddenCount = filteredRooms.length - visibleRooms.length;

  const viewResult = (rid) => {
    resultRidRef.current = rid;
        net.request('ROOM_RESULT', buildCmd('ROOM_RESULT', token, rid));
  };

  return (
    <div className="space-y-4">
      <PageHeader
        title="Phòng thi"
        subtitle={role === 'admin' ? 'Tạo phòng cho thí sinh và giám sát các phòng thi' : 'Tạo phòng mới hoặc tham gia phòng đang chờ'}
        actions={
          <>
            <Button variant="secondary" onClick={fetchRooms}>
              <RefreshCw size={16} className={loading ? 'animate-spin' : ''} /> Làm mới
            </Button>
            <Button onClick={() => setCreateOpen(true)}>
              <Plus size={16} /> Tạo phòng
            </Button>
          </>
        }
      />

      {/* Filters */}
      <div className="flex items-center gap-2 flex-wrap">
        <ListFilter size={16} className="text-slate-400" />
        {FILTERS.map((f) => (
          <button
            key={f.key}
            onClick={() => { setFilter(f.key); setShowAll(false); }}
            className={`px-3.5 py-1.5 rounded-full text-sm font-semibold transition-colors ${
              filter === f.key
                ? 'bg-brand-600 text-white shadow-sm'
                : 'bg-white/80 dark:bg-slate-800/60 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700 hover:border-brand-300'
            }`}
          >
            {f.label}
          </button>
        ))}
        <div className="relative ml-auto min-w-[180px] max-w-xs flex-1 sm:flex-none">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none" />
          <Input
            value={search}
            onChange={(e) => { setSearch(e.target.value); setShowAll(false); }}
            placeholder="Tìm phòng hoặc chủ phòng…"
            className="!pl-9 !py-1.5 text-sm"
          />
        </div>
      </div>

      {/* Room list */}
      {loading && rooms.length === 0 ? (
        <Card className="p-10 flex items-center justify-center text-slate-400">
          <Loader2 size={22} className="animate-spin mr-2" /> Đang tải danh sách phòng…
        </Card>
      ) : filteredRooms.length === 0 ? (
        <Card>
          <EmptyState
            icon={<DoorOpen size={40} />}
            title={q ? 'Không tìm thấy phòng' : 'Chưa có phòng nào'}
            desc={q ? `Không có phòng nào khớp "${search.trim()}".` : (filter === 'ALL' ? 'Hãy tạo phòng đầu tiên hoặc chờ người khác tạo.' : `Không có phòng nào ở trạng thái "${FILTERS.find(f => f.key === filter)?.label}".`)}
            action={<Button onClick={() => setCreateOpen(true)}><Plus size={16} /> Tạo phòng ngay</Button>}
          />
        </Card>
      ) : (
        <div>
        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-3">
          {visibleRooms.map((r) => (
            <Card key={r.rid} className="p-4 flex flex-col hover:shadow-card-hover transition-shadow">
              <div className="flex items-start justify-between gap-3 mb-3">
                <div className="min-w-0">
                  <h3 className="font-extrabold text-slate-900 dark:text-white truncate">{r.name}</h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">#{r.rid} • Chủ phòng: {r.owner}</p>
                </div>
                <StatusBadge status={r.status} />
              </div>
              <div className="flex items-center gap-4 text-sm text-slate-600 dark:text-slate-300 mb-3">
                <span className="inline-flex items-center gap-1.5"><Play size={14} className="text-brand-500" /> {r.n} câu</span>
                <span className="inline-flex items-center gap-1.5"><Clock size={14} className="text-slate-400" /> {fmtDuration(r.sec)}</span>
                <span className="inline-flex items-center gap-1.5"><Users size={14} className="text-slate-400" /> {r.members}/50</span>
              </div>
              <div className="flex gap-2 mt-auto">
                {r.status === 'WAITING' && r.owner === username && (
                  <Button size="sm" className="flex-1" onClick={() => enterRoom(r.rid)}>
                    <Eye size={15} /> Quản lý phòng
                  </Button>
                )}
                {r.status === 'WAITING' && r.owner !== username && role !== 'admin' && (
                  <Button size="sm" className="flex-1" onClick={() => joinRoom(r.rid)}>
                    <DoorOpen size={15} /> Tham gia
                  </Button>
                )}
                {r.status === 'FINISHED' && (
                  <Button variant="secondary" size="sm" className="flex-1" onClick={() => viewResult(r.rid)}>
                    <Trophy size={15} /> Xem kết quả
                  </Button>
                )}
                {r.status === 'RUNNING' && r.owner === username && (
                  <Button variant="secondary" size="sm" className="flex-1" onClick={() => enterRoom(r.rid)}>
                    <Eye size={15} /> Giám thị
                  </Button>
                )}
                {r.status === 'RUNNING' && r.owner !== username && (
                  <Badge tone="amber" className="flex-1 justify-center py-1.5">Đang diễn ra</Badge>
                )}
              </div>
            </Card>
          ))}
        </div>
        {hiddenCount > 0 && (
          <div className="mt-4 flex justify-center">
            <Button variant="secondary" onClick={() => setShowAll(true)}>
              <ChevronDown size={16} /> Xem thêm {hiddenCount} phòng
            </Button>
          </div>
        )}
        </div>
      )}

      <CreateRoomModal open={createOpen} onClose={() => setCreateOpen(false)} onCreate={createRoom} topicOptions={topicOptions} />
    </div>
  );
}
