// Ngân hàng câu hỏi mẫu cho chế độ DEMO OFFLINE (không cần server).
// Format giống qrec của protocol: content, 4 options, correct (0-3), difficulty, topic, explanation.

export const DEMO_QUESTIONS = [
  {
    content: 'Giao thức TCP đảm bảo điều gì?',
    opts: ['Tốc độ truyền cao nhất', 'Tin cậy, đúng thứ tự và không mất gói', 'Không cần kết nối', 'Truyền broadcast'],
    correct: 1, difficulty: 'medium', topic: 'net',
    explanation: 'TCP là giao thức hướng kết nối, đảm bảo tin cậy, thứ tự gói tin và kiểm soát lỗi.',
  },
  {
    content: 'Địa chỉ IP 192.168.1.1 thuộc lớp nào?',
    opts: ['Lớp A', 'Lớp B', 'Lớp C', 'Lớp D'],
    correct: 2, difficulty: 'easy', topic: 'net',
    explanation: '192.168.x.x nằm trong dải riêng 192.168.0.0/16 — lớp C theo phân loại cũ.',
  },
  {
    content: 'Cổng mặc định của giao thức HTTP là bao nhiêu?',
    opts: ['21', '22', '80', '443'],
    correct: 2, difficulty: 'easy', topic: 'net',
    explanation: 'HTTP dùng cổng 80, HTTPS dùng cổng 443.',
  },
  {
    content: 'Mô hình OSI có bao nhiêu tầng?',
    opts: ['4', '5', '7', '9'],
    correct: 2, difficulty: 'easy', topic: 'net',
    explanation: 'Mô hình OSI gồm 7 tầng: Physical, Data Link, Network, Transport, Session, Presentation, Application.',
  },
  {
    content: 'Giao thức nào dùng để phân giải tên miền thành địa chỉ IP?',
    opts: ['DHCP', 'DNS', 'FTP', 'SMTP'],
    correct: 1, difficulty: 'easy', topic: 'net',
    explanation: 'DNS (Domain Name System) phân giải tên miền ↔ địa chỉ IP.',
  },
  {
    content: 'Trong C, kiểu dữ liệu nào chiếm 4 byte trên hệ thống 32-bit?',
    opts: ['char', 'short', 'int', 'long long'],
    correct: 2, difficulty: 'easy', topic: 'c',
    explanation: 'int thường chiếm 4 byte (32 bit) trên hầu hết hệ thống hiện đại.',
  },
  {
    content: 'Kết quả của biểu thức 7 / 2 trong C là bao nhiêu?',
    opts: ['3.5', '3', '4', '2'],
    correct: 1, difficulty: 'medium', topic: 'c',
    explanation: 'Phép chia nguyên trong C: 7 / 2 = 3 (phần thập phân bị cắt).',
  },
  {
    content: 'Con trỏ trong C là gì?',
    opts: ['Một biến lưu trữ địa chỉ bộ nhớ', 'Một kiểu dữ liệu số nguyên', 'Một hàm đặc biệt', 'Một mảng động'],
    correct: 0, difficulty: 'medium', topic: 'c',
    explanation: 'Con trỏ (pointer) là biến lưu địa chỉ của một vùng nhớ khác.',
  },
  {
    content: 'Hàm nào dùng để in ra màn hình trong C?',
    opts: ['print()', 'echo()', 'printf()', 'cout'],
    correct: 2, difficulty: 'easy', topic: 'c',
    explanation: 'printf() thuộc thư viện stdio.h; cout là của C++.',
  },
  {
    content: 'Khai báo mảng int a[5] trong C chiếm bao nhiêu byte (giả sử int = 4 byte)?',
    opts: ['5 byte', '10 byte', '16 byte', '20 byte'],
    correct: 3, difficulty: 'medium', topic: 'c',
    explanation: '5 phần tử × 4 byte = 20 byte.',
  },
  {
    content: 'Hệ điều hành là gì?',
    opts: ['Phần mềm ứng dụng văn phòng', 'Phần mềm quản lý phần cứng và cung cấp dịch vụ cho chương trình', 'Một loại virus', 'Phần cứng máy tính'],
    correct: 1, difficulty: 'easy', topic: 'os',
    explanation: 'OS là lớp trung gian quản lý tài nguyên phần cứng và cung cấp API cho ứng dụng.',
  },
  {
    content: 'Tiến trình (process) khác luồng (thread) ở điểm nào?',
    opts: ['Tiến trình có không gian địa chỉ riêng, luồng chia sẻ bộ nhớ', 'Luồng nặng hơn tiến trình', 'Tiến trình không thể chạy song song', 'Không có khác biệt'],
    correct: 0, difficulty: 'hard', topic: 'os',
    explanation: 'Mỗi tiến trình có không gian địa chỉ riêng; các luồng trong cùng tiến trình chia sẻ bộ nhớ.',
  },
  {
    content: 'Deadlock xảy ra khi nào?',
    opts: ['CPU quá tải', 'Hai tiến trình chờ tài nguyên của nhau theo vòng tròn', 'Ổ cứng đầy', 'Mất điện'],
    correct: 1, difficulty: 'hard', topic: 'os',
    explanation: 'Deadlock = 4 điều kiện: mutual exclusion, hold & wait, no preemption, circular wait.',
  },
  {
    content: 'Trang nhớ (page) trong hệ điều hành có kích thước thường là bao nhiêu?',
    opts: ['1 KB', '4 KB', '1 MB', '64 KB'],
    correct: 1, difficulty: 'medium', topic: 'os',
    explanation: 'Kích thước trang điển hình là 4 KB (một số hệ thống 2 MB cho large pages).',
  },
  {
    content: 'Lệnh nào trong Linux dùng để xem tiến trình đang chạy?',
    opts: ['ls', 'ps', 'cd', 'mkdir'],
    correct: 1, difficulty: 'easy', topic: 'os',
    explanation: 'ps (process status) liệt kê tiến trình; ls xem thư mục, cd đổi thư mục, mkdir tạo thư mục.',
  },
  {
    content: 'Subnet mask 255.255.255.0 tương ứng với bao nhiêu địa chỉ host khả dụng?',
    opts: ['254', '256', '512', '1022'],
    correct: 0, difficulty: 'hard', topic: 'net',
    explanation: '/24 = 256 địa chỉ trừ network và broadcast = 254 host khả dụng.',
  },
  {
    content: 'Giao thức UDP khác TCP ở điểm nào?',
    opts: ['UDP chậm hơn TCP', 'UDP không đảm bảo tin cậy, không thiết lập kết nối', 'UDP chỉ dùng cho email', 'UDP mã hóa mặc định'],
    correct: 1, difficulty: 'medium', topic: 'net',
    explanation: 'UDP là giao thức không kết nối, không đảm bảo giao hàng — phù hợp streaming, DNS.',
  },
];

export const DEMO_TOPICS = [...new Set(DEMO_QUESTIONS.map((q) => q.topic))];

export function pickQuestions(n, topic = 'all', diff = 'mixed') {
  const pool = DEMO_QUESTIONS.filter(
    (q) => (topic === 'all' || q.topic === topic) && (diff === 'mixed' || q.difficulty === diff)
  );
  // Fisher-Yates shuffle
  for (let i = pool.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [pool[i], pool[j]] = [pool[j], pool[i]];
  }
  return pool.slice(0, Math.min(n, pool.length)).map((q, i) => ({
    qid: i + 1,
    content: q.content,
    opt_a: q.opts[0],
    opt_b: q.opts[1],
    opt_c: q.opts[2],
    opt_d: q.opts[3],
    difficulty: q.difficulty,
    _correct: q.correct,
    _expl: q.explanation,
    _topic: q.topic,
  }));
}
