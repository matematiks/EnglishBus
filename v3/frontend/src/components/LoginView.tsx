import { useState, type FormEvent } from 'react';
import { api, ApiError } from '../lib/api';
import type { UserMe } from '../types/api';

interface LoginViewProps {
  onAuthenticated: (token: string, user: UserMe) => void;
}

export function LoginView({ onAuthenticated }: LoginViewProps) {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [registerRole, setRegisterRole] = useState<'student' | 'teacher'>('student');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [teacherCode, setTeacherCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);

    const cleanUser = username.trim();
    if (!cleanUser || !password) {
      setError('Kullanıcı adı ve şifre gereklidir.');
      return;
    }

    setLoading(true);
    try {
      if (mode === 'login') {
        const res = await api.auth.login(cleanUser, password);
        onAuthenticated(res.access_token, res.user);
      } else {
        const reg = await api.auth.register(
          cleanUser,
          password,
          registerRole,
          registerRole === 'student' ? teacherCode : undefined,
        );
        if (reg.requires_approval) {
          setNotice(reg.message);
          setMode('login');
        } else {
          const loginRes = await api.auth.login(cleanUser, password);
          onAuthenticated(loginRes.access_token, loginRes.user);
        }
      }
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError('Sunucuya bağlanılamadı.');
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-8">
      <div className="w-full max-w-[420px] surface-card overflow-hidden">
        {/* Üst Kağıt-Mürekkep Marka Alanı */}
        <div className="p-6 bg-[var(--bg-paper)] border-b border-[var(--line)] space-y-4">
          <div className="flex items-center justify-between">
            <span
              className="text-xs font-mono-num font-bold px-2 py-0.5 rounded"
              style={{ background: 'var(--brass-soft)', color: 'var(--brass)' }}
            >
              ENGLISHBUS
            </span>
            <span className="text-xs font-mono-num text-[var(--ink-muted)]">ADIM TABANLI SRS</span>
          </div>

          <div>
            <h1 className="text-2xl font-bold tracking-tight">Zaman yok. Sadece adım var.</h1>
            <p className="text-sm text-[var(--ink-muted)] mt-1.5 leading-relaxed">
              Streak baskısı ve test kaygısı olmadan, günde 5 dakika sakin kelime yolculuğu.
            </p>
          </div>

          <svg viewBox="0 0 320 82" className="w-full h-auto" aria-hidden="true">
            <line
              x1="16"
              y1="64"
              x2="304"
              y2="64"
              stroke="var(--line-strong)"
              strokeWidth="2"
              strokeDasharray="5 5"
            />
            <circle cx="42" cy="64" r="6" fill="var(--park)" />
            <circle cx="154" cy="64" r="7" fill="#C81D25" stroke="var(--ink)" strokeWidth="1.5" />
            <circle
              cx="272"
              cy="64"
              r="6"
              fill="var(--bg-surface)"
              stroke="var(--line-strong)"
              strokeWidth="2"
            />
            <g transform="translate(126, 12)">
              <rect x="0" y="2" width="54" height="34" rx="5" fill="#C81D25" stroke="#182233" strokeWidth="1.5" />
              <rect x="0" y="17" width="54" height="3" fill="#F5F1E8" />
              <rect x="5" y="6" width="9" height="8" rx="1.5" fill="#F5F1E8" />
              <rect x="18" y="6" width="9" height="8" rx="1.5" fill="#F5F1E8" />
              <rect x="31" y="6" width="9" height="8" rx="1.5" fill="#F5F1E8" />
              <rect x="43" y="6" width="7" height="8" rx="1.5" fill="#EDE4CE" />
              <rect x="16" y="22" width="11" height="8" rx="1.5" fill="#F5F1E8" />
              <rect x="31" y="22" width="11" height="8" rx="1.5" fill="#F5F1E8" />
              <circle cx="13" cy="38" r="5" fill="#182233" />
              <circle cx="41" cy="38" r="5" fill="#182233" />
            </g>
          </svg>
        </div>

        {/* Form Alanı */}
        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div className="grid grid-cols-2 gap-1 p-1 rounded-lg border border-[var(--line)] bg-[var(--bg-paper)]">
            <button
              type="button"
              onClick={() => {
                setMode('login');
                setError(null);
              }}
              className="py-1.5 text-xs font-semibold rounded-md cursor-pointer transition-colors"
              style={
                mode === 'login'
                  ? { backgroundColor: 'var(--ink)', color: 'var(--bg-paper)' }
                  : { color: 'var(--ink-muted)' }
              }
            >
              Giriş Yap
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('register');
                setError(null);
              }}
              className="py-1.5 text-xs font-semibold rounded-md cursor-pointer transition-colors"
              style={
                mode === 'register'
                  ? { backgroundColor: 'var(--ink)', color: 'var(--bg-paper)' }
                  : { color: 'var(--ink-muted)' }
              }
            >
              Kayıt Ol
            </button>
          </div>

          {error && (
            <div className="px-3 py-2 rounded-md text-xs font-medium border border-[#C81D25]/40 bg-[#C81D25]/10 text-[#C81D25]">
              {error}
            </div>
          )}

          {notice && (
            <div
              className="px-3 py-2 rounded-md text-xs font-medium border"
              style={{ borderColor: 'var(--park)', background: 'var(--park-soft)', color: 'var(--park)' }}
            >
              {notice}
            </div>
          )}

          <div>
            <label htmlFor="auth-username" className="block text-xs font-medium text-[var(--ink-muted)] mb-1">
              Kullanıcı Adı
            </label>
            <input
              id="auth-username"
              type="text"
              autoComplete="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="demo"
              className="w-full px-3 py-2.5 text-sm rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)] focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="auth-password" className="block text-xs font-medium text-[var(--ink-muted)] mb-1">
              Şifre
            </label>
            <input
              id="auth-password"
              type="password"
              autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••"
              className="w-full px-3 py-2.5 text-sm rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)] focus:outline-none"
            />
          </div>

          {mode === 'register' && (
            <div className="space-y-3">
              <div>
                <span className="block text-xs font-medium text-[var(--ink-muted)] mb-1">
                  Hesap Türü
                </span>
                <div className="grid grid-cols-2 gap-1 p-1 rounded-lg border border-[var(--line)] bg-[var(--bg-paper)]">
                  <button
                    type="button"
                    onClick={() => setRegisterRole('student')}
                    className="py-1.5 text-xs font-semibold rounded-md cursor-pointer transition-colors"
                    style={
                      registerRole === 'student'
                        ? { backgroundColor: 'var(--park)', color: '#F5F1E8' }
                        : { color: 'var(--ink-muted)' }
                    }
                  >
                    Öğrenci
                  </button>
                  <button
                    type="button"
                    onClick={() => setRegisterRole('teacher')}
                    className="py-1.5 text-xs font-semibold rounded-md cursor-pointer transition-colors"
                    style={
                      registerRole === 'teacher'
                        ? { backgroundColor: 'var(--brass)', color: '#182233' }
                        : { color: 'var(--ink-muted)' }
                    }
                  >
                    Öğretmen
                  </button>
                </div>
              </div>

              {registerRole === 'student' ? (
                <div>
                  <label htmlFor="auth-teacher" className="block text-xs font-medium text-[var(--ink-muted)] mb-1">
                    Öğretmen Kodu (İsteğe Bağlı)
                  </label>
                  <input
                    id="auth-teacher"
                    type="text"
                    value={teacherCode}
                    onChange={(e) => setTeacherCode(e.target.value)}
                    placeholder="Örn: AB123"
                    className="w-full px-3 py-2.5 text-sm rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)] focus:outline-none"
                  />
                </div>
              ) : (
                <div
                  className="px-3 py-2 rounded-md text-xs border leading-relaxed"
                  style={{
                    borderColor: 'var(--brass)',
                    background: 'var(--brass-soft)',
                    color: 'var(--ink)',
                  }}
                >
                  Öğretmen hesapları yönetici onayından sonra aktif olur ve size özel bir davet kodu
                  üretilir.
                </div>
              )}
            </div>
          )}

          <button type="submit" disabled={loading} className="btn-primary w-full py-2.5 text-sm font-semibold cursor-pointer">
            {loading ? 'Bekleniyor...' : mode === 'login' ? 'Bileti Okut, Başla →' : 'Hesap Oluştur →'}
          </button>

          {mode === 'login' && (
            <p className="text-xs text-center text-[var(--ink-muted)]">
              Hızlı deneme hesabı:{' '}
              <button
                type="button"
                onClick={() => {
                  setUsername('demo');
                  setPassword('demo123');
                }}
                className="underline font-mono-num font-semibold text-[var(--ink)] cursor-pointer"
              >
                demo / demo123
              </button>
            </p>
          )}
        </form>
      </div>
    </div>
  );
}
