// Protocol helpers — port of gui/proto.py (docs/protocol.md is source of truth)

export const ERR_MESSAGES = {
  BAD_CREDENTIALS: 'Sai tài khoản hoặc mật khẩu',
  USER_EXISTS: 'Tên đăng nhập đã tồn tại',
  ALREADY_LOGGED_IN: 'Tài khoản đang đăng nhập ở nơi khác',
  NOT_AUTHENTICATED: 'Phiên hết hạn — vui lòng đăng nhập lại',
  FORBIDDEN: 'Bạn không đủ quyền thực hiện thao tác này',
  BAD_STATE: 'Thao tác không hợp lệ ở trạng thái hiện tại',
  NO_ROOM: 'Phòng không tồn tại',
  ROOM_STARTED: 'Phòng đã bắt đầu',
  ALREADY_JOINED: 'Bạn đã ở trong phòng này',
  ROOM_FULL: 'Phòng đã đủ số lượng thí sinh',
  ROOM_NOT_FINISHED: 'Phòng chưa kết thúc — chưa có kết quả',
  EXAM_ENDED: 'Đã hết giờ làm bài',
  ALREADY_SUBMITTED: 'Bài đã được nộp',
  NOT_ENOUGH_QUESTIONS: 'Ngân hàng không đủ câu hỏi theo cấu hình',
  NOTFOUND: 'Đối tượng yêu cầu không tồn tại',
  BAD_ARGS: 'Dữ liệu nhập không hợp lệ',
  UNKNOWN_CMD: 'Lệnh không hợp lệ',
  LINE_TOO_LONG: 'Gói tin quá dài',
  TIMEOUT: 'Hết thời gian xác thực — vui lòng đăng nhập lại',
  INTERNAL: 'Lỗi hệ thống — thử lại sau',
  GATEWAY: 'Không kết nối được tới máy chủ quiz',
};

export function escapeField(val) {
  if (val === null || val === undefined) return '';
  return String(val)
    .replace(/%/g, '%25')
    .replace(/\|/g, '%7C')
    .replace(/\n/g, '%0A')
    .replace(/\r/g, '%0D')
    .replace(/:/g, '%3A')
    .replace(/,/g, '%2C');
}

export function unescapeField(val) {
  if (!val) return '';
  try {
    return decodeURIComponent(val);
  } catch {
    return val;
  }
}

export function buildCmd(cmd, ...args) {
  return [cmd, ...args.map(escapeField)].join('|');
}

// qrec: qid:content:optA:optB:optC:optD:difficulty  (fields already %-escaped on wire)
export function parseQrec(qrecStr) {
  const parts = qrecStr.split(':');
  if (parts.length < 7) return null;
  const qid = parseInt(parts[0], 10);
  if (!Number.isFinite(qid)) return null;
  return {
    qid,
    content: unescapeField(parts[1]),
    opt_a: unescapeField(parts[2]),
    opt_b: unescapeField(parts[3]),
    opt_c: unescapeField(parts[4]),
    opt_d: unescapeField(parts[5]),
    difficulty: unescapeField(parts[6]),
  };
}

// Parse the question list tail of OK|STARTED / EVT|EXAM / OK|PRACTICE / OK|RESUME
export function parseExamBody(parts, startIdx = 5) {
  const questions = [];
  for (let i = startIdx; i < parts.length; i++) {
    if (!parts[i]) continue;
    const q = parseQrec(parts[i]);
    if (q) questions.push(q);
  }
  return questions;
}

export function parseErr(payload) {
  const parts = payload.split('|');
  const code = parts[1] || 'INTERNAL';
  const rawDesc = parts.length > 2 ? unescapeField(parts.slice(2).join('|')) : '';
  let friendly = ERR_MESSAGES[code] || rawDesc || code;
  if (rawDesc && !['BAD_CREDENTIALS', 'USER_EXISTS', 'ALREADY_LOGGED_IN'].includes(code)) {
    friendly = `${friendly} (${rawDesc})`;
  }
  return { code, message: friendly };
}

export const OPT_LABELS = ['A', 'B', 'C', 'D'];
export const DIFF_LABELS = { easy: 'Dễ', medium: 'Trung bình', hard: 'Khó', mixed: 'Hỗn hợp' };

export const TOPICS = [
  { value: 'all', label: 'Tất cả chủ đề' },
  { value: 'net', label: 'Mạng máy tính' },
  { value: 'c', label: 'Lập trình C' },
  { value: 'os', label: 'Hệ điều hành' },
  { value: 'db', label: 'Cơ sở dữ liệu' },
  { value: 'algo', label: 'Giải thuật' },
  { value: 'web', label: 'Công nghệ web' },
];

export function topicLabel(value) {
  const t = TOPICS.find((x) => x.value === value);
  return t ? t.label : value;
}

// TOPICS|token -> "OK|<topic>:<count>|<topic>:<count>" — topic escape theo wire format
export function parseTopicReply(payload) {
  const parts = payload.split('|');
  const out = [];
  for (let i = 1; i < parts.length; i++) {
    const m = parts[i].match(/^(.*):(\d+)$/);
    if (m) out.push({ value: unescapeField(m[1]), count: parseInt(m[2], 10) });
  }
  return out;
}

// option cho dropdown chu de: 'all' truoc, chu de quen thuoc co label tieng Viet,
// chu de moi admin them hien nguyen van kem so cau. Rong -> fallback hardcode.
export function mergeTopicOptions(entries) {
  if (!entries || entries.length === 0) return TOPICS;
  const opts = [{ value: 'all', label: 'Tất cả chủ đề' }];
  for (const e of entries) {
    opts.push({ value: e.value, label: topicLabel(e.value) + ' (' + e.count + ')' });
  }
  return opts;
}

export function blankAnswers(n) {
  return Array(n + 1).fill(-1);
}

// Quy tắc khớp server (auth.c): 3-20 ký tự, chỉ A-Za-z0-9_
export function checkUsername(u) {
  if (u.includes('@')) return 'Tên đăng nhập không phải email. Dùng 3-20 ký tự gồm chữ, số hoặc dấu _ (ví dụ: sinhvien01).';
  if (u.length < 3 || u.length > 20) return 'Tên đăng nhập phải từ 3 đến 20 ký tự.';
  if (!/^[A-Za-z0-9_]+$/.test(u)) return 'Tên đăng nhập chỉ gồm chữ không dấu, số và dấu gạch dưới (_).';
  return '';
}

export function fmtTime(ts) {
  if (!ts || !Number.isFinite(Number(ts)) || Number(ts) <= 0) return '-';
  const d = new Date(Number(ts) * 1000);
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}

export function fmtClock(ts) {
  if (!ts || !Number.isFinite(Number(ts)) || Number(ts) <= 0) return '(hết giờ)';
  const d = new Date(Number(ts) * 1000);
  const p = (n) => String(n).padStart(2, '0');
  return `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
}

export function fmtDuration(sec) {
  sec = Number(sec) || 0;
  if (sec >= 3600) return `${Math.floor(sec / 3600)}h${Math.round((sec % 3600) / 60)}p`;
  if (sec >= 60) return `${Math.floor(sec / 60)} phút`;
  return `${sec} giây`;
}
