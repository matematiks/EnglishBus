import { useEffect, useState } from 'react';
import { Check, CheckCheck, Mail, X } from 'lucide-react';
import { api, ApiError } from '../lib/api';
import type { InboxMessageItem } from '../types/api';

interface InboxSheetProps {
  onClose: () => void;
  onUnreadChange: (unreadCount: number) => void;
}

const MESSAGE_TYPE_STYLE: Record<string, { label: string; border: string; badgeBg: string; badgeColor: string }> = {
  warning: {
    label: 'UYARI',
    border: '#C81D25',
    badgeBg: 'rgba(200, 29, 37, 0.12)',
    badgeColor: '#C81D25',
  },
  success: {
    label: 'BAŞARI',
    border: 'var(--park)',
    badgeBg: 'var(--park-soft)',
    badgeColor: 'var(--park)',
  },
  teacher_note: {
    label: 'ÖĞRETMEN NOTU',
    border: 'var(--park)',
    badgeBg: 'var(--park-soft)',
    badgeColor: 'var(--park)',
  },
  announcement: {
    label: 'DUYURU',
    border: 'var(--brass)',
    badgeBg: 'var(--brass-soft)',
    badgeColor: 'var(--brass)',
  },
  info: {
    label: 'BİLGİ',
    border: 'var(--line-strong)',
    badgeBg: 'var(--bg-subtle)',
    badgeColor: 'var(--ink-muted)',
  },
};

export function InboxSheet({ onClose, onUnreadChange }: InboxSheetProps) {
  const [messages, setMessages] = useState<InboxMessageItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [markingId, setMarkingId] = useState<number | null>(null);
  const [markingAll, setMarkingAll] = useState(false);

  async function loadInbox() {
    setLoading(true);
    setError(null);
    try {
      const res = await api.messages.inbox();
      setMessages(res.messages);
      onUnreadChange(res.unread_count);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Mesajlar yüklenemedi.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadInbox();
  }, []);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape') onClose();
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [onClose]);

  async function handleMarkRead(msgId: number) {
    setMarkingId(msgId);
    try {
      const res = await api.messages.markRead(msgId);
      setMessages((prev) => {
        const next = prev.map((m) =>
          m.id === msgId ? { ...m, is_read: true, read_at: res.read_at } : m,
        );
        onUnreadChange(next.filter((m) => !m.is_read).length);
        return next;
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Mesaj okundu işaretlenemedi.');
    } finally {
      setMarkingId(null);
    }
  }

  async function handleReadAll() {
    if (!window.confirm('Tüm okunmamış mesajları okundu olarak işaretlemek istiyor musunuz?')) {
      return;
    }
    setMarkingAll(true);
    try {
      await api.messages.readAll();
      setMessages((prev) => prev.map((m) => ({ ...m, is_read: true })));
      onUnreadChange(0);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Mesajlar işaretlenemedi.');
    } finally {
      setMarkingAll(false);
    }
  }

  const hasUnread = messages.some((m) => !m.is_read);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label="Gelen Kutusu"
    >
      <div
        className="w-full max-w-[540px] surface-card p-5 space-y-4 max-h-[85vh] flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-[var(--line)] pb-3 gap-2">
          <div className="flex items-center gap-2">
            <Mail className="w-4 h-4 text-[var(--accent)]" />
            <h2 className="font-bold text-base">Gelen Kutusu</h2>
          </div>

          <div className="flex items-center gap-2">
            {hasUnread && (
              <button
                type="button"
                disabled={markingAll}
                onClick={() => void handleReadAll()}
                className="btn-secondary px-2.5 py-1 text-[11px] font-semibold flex items-center gap-1 cursor-pointer"
              >
                <CheckCheck className="w-3.5 h-3.5 text-[var(--park)]" />
                {markingAll ? 'İşaretleniyor...' : 'Tümünü Okundu İşaretle'}
              </button>
            )}
            <button
              type="button"
              onClick={onClose}
              className="p-1.5 rounded-md border border-[var(--line)] cursor-pointer"
              aria-label="Kapat"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {error && (
          <div className="px-3 py-2 rounded-md text-xs border border-[#C81D25]/40 bg-[#C81D25]/10 text-[#C81D25]">
            {error}
          </div>
        )}

        <div className="flex-1 overflow-y-auto space-y-2.5 pr-1">
          {loading ? (
            <p className="text-sm text-[var(--ink-muted)] py-6 text-center">Yükleniyor...</p>
          ) : messages.length === 0 ? (
            <div className="py-10 text-center space-y-1 border border-dashed border-[var(--line-strong)] rounded-lg bg-[var(--bg-paper)]">
              <p className="text-sm font-medium">Henüz mesajınız yok.</p>
              <p className="text-xs text-[var(--ink-muted)]">
                Öğretmeninizden veya yöneticiden gelen duyurular burada görünür.
              </p>
            </div>
          ) : (
            messages.map((m) => {
              const typeMeta = MESSAGE_TYPE_STYLE[m.message_type] ?? MESSAGE_TYPE_STYLE.info;
              return (
                <div
                  key={m.id}
                  className="p-3.5 rounded-lg border space-y-2"
                  style={{
                    borderColor: m.is_read ? 'var(--line)' : typeMeta.border,
                    background: m.is_read ? 'var(--bg-paper)' : 'var(--bg-surface)',
                  }}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        {!m.is_read && (
                          <span
                            className="w-2 h-2 rounded-full shrink-0"
                            style={{ background: '#C81D25' }}
                          />
                        )}
                        <span
                          className="text-[10px] font-mono-num font-bold px-1.5 py-0.5 rounded"
                          style={{
                            background: typeMeta.badgeBg,
                            color: typeMeta.badgeColor,
                          }}
                        >
                          {typeMeta.label}
                        </span>
                        <h3 className="text-sm font-bold leading-snug">{m.subject}</h3>
                      </div>
                      <p className="text-[11px] font-mono-num text-[var(--ink-muted)]">
                        Gönderen: {m.sender_username}
                        {m.sent_at ? ` · ${new Date(m.sent_at).toLocaleString('tr-TR')}` : ''}
                      </p>
                    </div>

                    {!m.is_read ? (
                      <button
                        type="button"
                        disabled={markingId === m.id}
                        onClick={() => void handleMarkRead(m.id)}
                        className="btn-secondary px-2.5 py-1 text-[11px] font-semibold flex items-center gap-1 shrink-0 cursor-pointer"
                      >
                        <Check className="w-3 h-3" />
                        Okundu İşaretle
                      </button>
                    ) : (
                      <span className="text-[11px] font-mono-num text-[var(--park)] shrink-0">
                        Okundu
                      </span>
                    )}
                  </div>

                  <p className="text-xs text-[var(--ink)] whitespace-pre-wrap leading-relaxed">
                    {m.body}
                  </p>
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}
