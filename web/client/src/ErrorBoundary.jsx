import React from 'react';

// ErrorBoundary — hiển thị lỗi render thay vì màn hình trắng.
export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidCatch(error, info) {
    console.error('[ErrorBoundary]', error, info?.componentStack);
  }

  render() {
    if (this.state.error) {
      const msg = this.state.error?.message || String(this.state.error);
      const stack = this.state.error?.stack || '';
      return (
        <div style={{
          minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center',
          background: '#0f172a', color: '#e2e8f0', fontFamily: 'system-ui, sans-serif', padding: 24,
        }}>
          <div style={{ maxWidth: 640, width: '100%' }}>
            <h1 style={{ fontSize: 20, fontWeight: 800, color: '#f87171', marginBottom: 8 }}>
              Ứng dụng gặp lỗi
            </h1>
            <pre style={{
              background: '#1e293b', border: '1px solid #334155', borderRadius: 12,
              padding: 16, fontSize: 13, whiteSpace: 'pre-wrap', wordBreak: 'break-word',
              color: '#fca5a5', marginBottom: 12,
            }}>
              {msg}
            </pre>
            {stack && (
              <pre style={{
                background: '#0b1220', border: '1px solid #1e293b', borderRadius: 12,
                padding: 16, fontSize: 12, whiteSpace: 'pre-wrap', wordBreak: 'break-word',
                color: '#94a3b8', maxHeight: 300, overflow: 'auto',
              }}>
                {stack}
              </pre>
            )}
            <button
              onClick={() => window.location.reload()}
              style={{
                marginTop: 16, padding: '10px 20px', borderRadius: 10, border: 'none',
                background: '#4f46e5', color: '#fff', fontWeight: 700, cursor: 'pointer',
              }}
            >
              Tải lại trang
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
