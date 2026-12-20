import { useEffect, useState, type ChangeEvent, type FormEvent } from 'react';
import {
  ArrowLeft,
  BookOpen,
  Check,
  Database,
  Download,
  Edit3,
  Eye,
  HardDrive,
  KeyRound,
  Megaphone,
  Plus,
  RotateCcw,
  ScrollText,
  Search,
  Settings,
  Shield,
  Trash2,
  Upload,
  Users,
  X,
} from 'lucide-react';
import { api, ApiError } from '../lib/api';
import type {
  AdminBackupItem,
  AdminBackupPreview,
  AdminCourseItem,
  AdminDbTableRowsResponse,
  AdminDbTableSummary,
  AdminLogItem,
  AdminSentenceItem,
  AdminStatsResponse,
  AdminUnitItem,
  AdminUserItem,
  AdminWordItem,
  AdminWordSearchItem,
  UserMe,
} from '../types/api';

interface AdminPanelViewProps {
  currentUser: UserMe;
  onBack: () => void;
}

type AdminTab = 'overview' | 'users' | 'content' | 'messages' | 'backups' | 'logs';

type EditModalState =
  | { kind: 'course'; item: AdminCourseItem }
  | { kind: 'unit'; item: AdminUnitItem }
  | { kind: 'word'; item: AdminWordItem }
  | { kind: 'sentence'; item: AdminSentenceItem }
  | null;

export function AdminPanelView({ currentUser, onBack }: AdminPanelViewProps) {
  const [tab, setTab] = useState<AdminTab>('overview');
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Overview & Settings
  const [stats, setStats] = useState<AdminStatsResponse | null>(null);
  const [reqApproval, setReqApproval] = useState(false);
  const [maintMode, setMaintMode] = useState(false);
  const [maintMsg, setMaintMsg] = useState('');
  const [savingSettings, setSavingSettings] = useState(false);

  // Users
  const [users, setUsers] = useState<AdminUserItem[]>([]);
  const [roleFilter, setRoleFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');

  // Content CRUD + Search + Edit Modal
  const [courses, setCourses] = useState<AdminCourseItem[]>([]);
  const [selectedCourseId, setSelectedCourseId] = useState<number | null>(null);
  const [units, setUnits] = useState<AdminUnitItem[]>([]);
  const [selectedUnitId, setSelectedUnitId] = useState<number | null>(null);
  const [words, setWords] = useState<AdminWordItem[]>([]);

  const [wordSearchQ, setWordSearchQ] = useState('');
  const [wordSearchResults, setWordSearchResults] = useState<AdminWordSearchItem[]>([]);
  const [wordSearching, setWordSearching] = useState(false);

  const [newCourseName, setNewCourseName] = useState('');
  const [newCourseLevel, setNewCourseLevel] = useState('A1');
  const [newUnitName, setNewUnitName] = useState('');
  const [newWordEn, setNewWordEn] = useState('');
  const [newWordTr, setNewWordTr] = useState('');
  const [bulkLines, setBulkLines] = useState('');

  const [sentences, setSentences] = useState<AdminSentenceItem[]>([]);
  const [sentencesTotal, setSentencesTotal] = useState(0);
  const [sentencesLoadingMore, setSentencesLoadingMore] = useState(false);
  const [sentenceSearchQ, setSentenceSearchQ] = useState('');
  const [newSentEn, setNewSentEn] = useState('');
  const [newSentTr, setNewSentTr] = useState('');
  const [bulkSentences, setBulkSentences] = useState('');

  const SENTENCE_PAGE_SIZE = 50;

  const [editModal, setEditModal] = useState<EditModalState>(null);
  const [editForm, setEditForm] = useState<Record<string, unknown>>({});

  // Messages
  const [msgTargetMode, setMsgTargetMode] = useState<'group' | 'single'>('group');
  const [msgRoleFilter, setMsgRoleFilter] = useState<'all' | 'student' | 'teacher' | 'admin'>('all');
  const [msgRecipientId, setMsgRecipientId] = useState<string>('');
  const [msgType, setMsgType] = useState<string>('announcement');
  const [msgSubject, setMsgSubject] = useState('');
  const [msgBody, setMsgBody] = useState('');

  // Backups
  const [backups, setBackups] = useState<AdminBackupItem[]>([]);
  const [backupPreview, setBackupPreview] = useState<AdminBackupPreview | null>(null);

  // Logs & DB
  const [logs, setLogs] = useState<AdminLogItem[]>([]);
  const [dbTables, setDbTables] = useState<AdminDbTableSummary[]>([]);
  const [selectedTable, setSelectedTable] = useState<string>('users');
  const [dbRows, setDbRows] = useState<AdminDbTableRowsResponse | null>(null);

  function flashNotice(msg: string) {
    setError(null);
    setNotice(msg);
  }

  async function loadStats() {
    try {
      const s = await api.admin.stats();
      setStats(s);
      setReqApproval(s.settings.require_student_approval);
      setMaintMode(s.settings.maintenance_mode);
      setMaintMsg(s.settings.maintenance_message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'İstatistikler alınamadı.');
    }
  }

  async function loadUsers() {
    try {
      const res = await api.admin.users({
        role: roleFilter,
        approval_status: statusFilter,
        search: searchQuery,
      });
      setUsers(res.users);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Kullanıcılar alınamadı.');
    }
  }

  async function loadCourses() {
    try {
      const res = await api.admin.courses();
      setCourses(res.courses);
      if (res.courses.length > 0 && !res.courses.some((c) => c.id === selectedCourseId)) {
        setSelectedCourseId(res.courses[0].id);
      } else if (res.courses.length === 0) {
        setSelectedCourseId(null);
        setUnits([]);
        setWords([]);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Kurslar alınamadı.');
    }
  }

  async function loadUnits(courseId: number) {
    try {
      const res = await api.admin.units(courseId);
      setUnits(res.units);
      if (res.units.length > 0 && !res.units.some((u) => u.id === selectedUnitId)) {
        setSelectedUnitId(res.units[0].id);
      } else if (res.units.length === 0) {
        setSelectedUnitId(null);
        setWords([]);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Üniteler alınamadı.');
    }
  }

  async function loadWords(unitId: number) {
    try {
      const res = await api.admin.words(unitId);
      setWords(res.words);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Kelimeler alınamadı.');
    }
  }

  async function loadSentences(courseId: number, q = sentenceSearchQ, append = false) {
    try {
      const offset = append ? sentences.length : 0;
      if (append) setSentencesLoadingMore(true);
      const res = await api.admin.sentences.list(courseId, q, SENTENCE_PAGE_SIZE, offset);
      setSentences((prev) => (append ? [...prev, ...res.sentences] : res.sentences));
      setSentencesTotal(res.total_count ?? res.sentences.length);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Cümleler alınamadı.');
    } finally {
      if (append) setSentencesLoadingMore(false);
    }
  }

  async function loadBackups() {
    try {
      const res = await api.admin.backups.list();
      setBackups(res.backups);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Yedek listesi alınamadı.');
    }
  }

  async function loadLogsAndDb(tableToLoad = selectedTable) {
    try {
      const [logsRes, tablesRes, rowsRes] = await Promise.all([
        api.admin.logs(50),
        api.admin.db.tables(),
        api.admin.db.tableRows(tableToLoad, 40),
      ]);
      setLogs(logsRes.logs);
      setDbTables(tablesRes.tables);
      setDbRows(rowsRes);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Loglar veya veritabanı okunamadı.');
    }
  }

  useEffect(() => {
    void loadStats();
  }, []);

  useEffect(() => {
    if (tab === 'users' || tab === 'messages') void loadUsers();
    if (tab === 'content') void loadCourses();
    if (tab === 'backups') void loadBackups();
    if (tab === 'logs') void loadLogsAndDb(selectedTable);
  }, [tab]);

  useEffect(() => {
    if (tab === 'users') void loadUsers();
  }, [roleFilter, statusFilter]);

  useEffect(() => {
    if (selectedCourseId !== null && tab === 'content') {
      void loadUnits(selectedCourseId);
      void loadSentences(selectedCourseId, sentenceSearchQ);
    }
  }, [selectedCourseId, tab]);

  useEffect(() => {
    if (selectedUnitId !== null && tab === 'content') {
      void loadWords(selectedUnitId);
    }
  }, [selectedUnitId, tab]);

  // 300ms Debounced Live Word Search
  useEffect(() => {
    if (tab !== 'content') return;
    const trimmed = wordSearchQ.trim();
    if (!trimmed) {
      setWordSearchResults([]);
      return;
    }
    const timer = window.setTimeout(() => {
      setWordSearching(true);
      api.admin
        .searchWords(trimmed)
        .then((res) => setWordSearchResults(res.words))
        .catch(() => {})
        .finally(() => setWordSearching(false));
    }, 300);
    return () => window.clearTimeout(timer);
  }, [wordSearchQ, tab]);

  async function handleSaveSettings(e: FormEvent) {
    e.preventDefault();
    setSavingSettings(true);
    setError(null);
    setNotice(null);
    try {
      await api.admin.updateSettings({
        require_student_approval: reqApproval,
        maintenance_mode: maintMode,
        maintenance_message: maintMsg,
      });
      await loadStats();
      flashNotice('Sistem ayarları kaydedildi.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Ayarlar kaydedilemedi.');
    } finally {
      setSavingSettings(false);
    }
  }

  async function handleDownloadInstantBackup() {
    setError(null);
    try {
      await api.admin.downloadBackup();
      flashNotice('Anlık JSON yedek dosyası indirildi.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Yedek indirilemedi.');
    }
  }

  async function handleCreateServerBackup() {
    setError(null);
    try {
      await api.admin.backups.create();
      await loadBackups();
      flashNotice('Sunucuda yeni yedek oluşturuldu.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Sunucu yedeği oluşturulamadı.');
    }
  }

  async function handlePreviewBackup(id: number) {
    try {
      const prev = await api.admin.backups.preview(id);
      setBackupPreview(prev);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Önizleme alınamadı.');
    }
  }

  async function handleRestoreBackup(b: AdminBackupItem) {
    if (
      !window.confirm(
        `"${b.filename}" yedeğini mevcut veritabanı ile birleştirmek (Merge Restore) istiyor musunuz?`,
      )
    ) {
      return;
    }
    if (!window.confirm('Son onay: Eksik kurs, ünite, kelime ve kullanıcı ilerlemeleri eklenecek. Devam edilsin mi?')) {
      return;
    }
    try {
      const res = await api.admin.backups.restore(b.id);
      await Promise.all([loadBackups(), loadStats()]);
      flashNotice(
        `Geri yükleme tamamlandı: +${res.summary.added_courses ?? 0} kurs, +${res.summary.added_units ?? 0} ünite, +${res.summary.added_words ?? 0} kelime, +${res.summary.added_word_progress ?? 0} ilerleme.`,
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Geri yükleme başarısız.');
    }
  }

  async function handleUploadRestoreFile(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    if (!window.confirm(`"${file.name}" dosyasından Merge Geri Yükleme yapılsın mı?`)) return;

    try {
      const text = await file.text();
      const parsed = JSON.parse(text) as Record<string, unknown>;
      const res = await api.admin.backups.restoreUpload(parsed);
      await loadStats();
      flashNotice(
        `Dosyadan geri yükleme tamamlandı: +${res.summary.added_courses ?? 0} kurs, +${res.summary.added_words ?? 0} kelime.`,
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'JSON dosyası okunamadı veya geçersiz.');
    }
  }

  async function handleDeleteBackup(b: AdminBackupItem) {
    if (!window.confirm(`"${b.filename}" yedeğini kalıcı olarak silmek istiyor musunuz?`)) return;
    try {
      await api.admin.backups.remove(b.id);
      await loadBackups();
      flashNotice('Yedek silindi.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Yedek silinemedi.');
    }
  }

  async function handleApproveUser(userId: number) {
    try {
      await api.admin.approveUser(userId);
      await Promise.all([loadUsers(), loadStats()]);
      flashNotice('Kullanıcı onaylandı.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Onay işlemi başarısız.');
    }
  }

  async function handleRejectUser(userId: number) {
    try {
      await api.admin.rejectUser(userId);
      await Promise.all([loadUsers(), loadStats()]);
      flashNotice('Kullanıcı reddedildi.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Reddetme başarısız.');
    }
  }

  async function handleRoleChange(userId: number, role: 'student' | 'teacher' | 'admin') {
    try {
      await api.admin.updateUserRole(userId, role);
      await loadUsers();
      flashNotice('Kullanıcı rolü güncellendi.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Rol değiştirilemedi.');
    }
  }

  async function handleResetPassword(u: AdminUserItem) {
    const pw = window.prompt(`"${u.username}" için yeni şifre (en az 6 karakter):`);
    if (!pw) return;
    if (pw.length < 6) {
      setError('Yeni şifre en az 6 karakter olmalıdır.');
      return;
    }
    try {
      await api.admin.resetUserPassword(u.id, pw);
      flashNotice(`"${u.username}" kullanıcısının şifresi sıfırlandı.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Şifre sıfırlanamadı.');
    }
  }

  async function handleDeleteUser(u: AdminUserItem) {
    if (!window.confirm(`"${u.username}" hesabını kalıcı olarak silmek istiyor musunuz?`)) return;
    try {
      await api.admin.deleteUser(u.id);
      await Promise.all([loadUsers(), loadStats()]);
      flashNotice(`"${u.username}" silindi.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Kullanıcı silinemedi.');
    }
  }

  function openCourseEdit(c: AdminCourseItem) {
    setEditModal({ kind: 'course', item: c });
    setEditForm({
      name: c.name,
      level: c.level,
      description: c.description || '',
      order_number: c.order_number,
      lock_units: c.lock_units,
      is_published: c.is_published,
    });
  }

  function openUnitEdit(u: AdminUnitItem) {
    setEditModal({ kind: 'unit', item: u });
    setEditForm({
      name: u.name,
      stop_label: u.stop_label || u.name,
      order_number: u.order_number,
    });
  }

  function openWordEdit(w: AdminWordItem) {
    setEditModal({ kind: 'word', item: w });
    setEditForm({
      english: w.english,
      turkish: w.turkish,
      image_url: w.image_url || '',
      audio_en_url: w.audio_en_url || '',
      audio_tr_url: w.audio_tr_url || '',
      order_number: w.order_number,
    });
  }

  function openSentenceEdit(s: AdminSentenceItem) {
    setEditModal({ kind: 'sentence', item: s });
    setEditForm({
      english: s.english,
      turkish: s.turkish,
      key_word: s.key_word || '',
      required_words: s.required_words || '',
      image_url: s.image_url || '',
    });
  }

  async function handleEditSubmit(e: FormEvent) {
    e.preventDefault();
    if (!editModal) return;
    try {
      if (editModal.kind === 'course') {
        await api.admin.updateCourse(editModal.item.id, {
          name: String(editForm.name || '').trim(),
          level: String(editForm.level || 'A1').trim(),
          description: String(editForm.description || ''),
          order_number: Math.max(1, Number(editForm.order_number) || 1),
          lock_units: Boolean(editForm.lock_units),
          is_published: Boolean(editForm.is_published),
        });
        await loadCourses();
        flashNotice('Kurs güncellendi.');
      } else if (editModal.kind === 'unit') {
        await api.admin.updateUnit(editModal.item.id, {
          name: String(editForm.name || '').trim(),
          stop_label: String(editForm.stop_label || '').trim(),
          order_number: Math.max(1, Number(editForm.order_number) || 1),
        });
        if (selectedCourseId !== null) await loadUnits(selectedCourseId);
        flashNotice('Ünite güncellendi.');
      } else if (editModal.kind === 'word') {
        await api.admin.updateWord(editModal.item.id, {
          english: String(editForm.english || '').trim(),
          turkish: String(editForm.turkish || '').trim(),
          image_url: String(editForm.image_url || '').trim() || null,
          audio_en_url: String(editForm.audio_en_url || '').trim() || null,
          audio_tr_url: String(editForm.audio_tr_url || '').trim() || null,
          order_number: Math.max(1, Number(editForm.order_number) || 1),
        });
        if (selectedUnitId !== null) await loadWords(selectedUnitId);
        if (wordSearchQ.trim()) {
          const res = await api.admin.searchWords(wordSearchQ.trim());
          setWordSearchResults(res.words);
        }
        flashNotice('Kelime güncellendi.');
      } else if (editModal.kind === 'sentence') {
        await api.admin.sentences.update(editModal.item.id, {
          english: String(editForm.english || '').trim(),
          turkish: String(editForm.turkish || '').trim(),
          key_word: String(editForm.key_word || '').trim() || null,
          required_words: String(editForm.required_words || '').trim(),
          image_url: String(editForm.image_url || '').trim() || null,
        });
        if (selectedCourseId !== null) await loadSentences(selectedCourseId, sentenceSearchQ);
        flashNotice('Cümle güncellendi.');
      }
      setEditModal(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Güncelleme başarısız.');
    }
  }

  async function handleCreateSentence(e: FormEvent) {
    e.preventDefault();
    if (selectedCourseId === null || !newSentEn.trim() || !newSentTr.trim()) return;
    try {
      await api.admin.sentences.create(selectedCourseId, {
        english: newSentEn.trim(),
        turkish: newSentTr.trim(),
        unit_id: selectedUnitId,
      });
      setNewSentEn('');
      setNewSentTr('');
      await loadSentences(selectedCourseId, sentenceSearchQ);
      flashNotice('Cümle eklendi ve gerekli kelimeler otomatik eşleştirildi.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Cümle eklenemedi.');
    }
  }

  async function handleBulkSentences(e: FormEvent) {
    e.preventDefault();
    if (selectedCourseId === null || !bulkSentences.trim()) return;
    try {
      const res = await api.admin.sentences.bulkCreate(
        selectedCourseId,
        bulkSentences,
        selectedUnitId,
      );
      setBulkSentences('');
      await loadSentences(selectedCourseId, sentenceSearchQ);
      flashNotice(
        `${res.created_count} cümle eklendi${res.skipped_count > 0 ? `, ${res.skipped_count} satır atlandı` : ''}.`,
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Toplu cümle eklenemedi.');
    }
  }

  async function handleDeleteSentence(sentenceId: number, label: string) {
    if (!window.confirm(`"${label}" cümlesini silmek istiyor musunuz?`)) return;
    try {
      await api.admin.sentences.remove(sentenceId);
      if (selectedCourseId !== null) await loadSentences(selectedCourseId, sentenceSearchQ);
      flashNotice('Cümle silindi.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Cümle silinemedi.');
    }
  }

  async function handleCreateCourse(e: FormEvent) {
    e.preventDefault();
    if (!newCourseName.trim()) return;
    try {
      const res = await api.admin.createCourse({
        name: newCourseName.trim(),
        level: newCourseLevel.trim() || 'A1',
      });
      setNewCourseName('');
      await loadCourses();
      setSelectedCourseId(res.course.id);
      flashNotice('Yeni kurs eklendi.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Kurs oluşturulamadı.');
    }
  }

  async function handleDeleteCourse(courseId: number) {
    if (!window.confirm('Kursu ve içindeki tüm üniteleri/kelimeleri silmek istiyor musunuz?')) return;
    try {
      await api.admin.deleteCourse(courseId);
      await loadCourses();
      flashNotice('Kurs silindi.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Kurs silinemedi.');
    }
  }

  async function handleCreateUnit(e: FormEvent) {
    e.preventDefault();
    if (selectedCourseId === null || !newUnitName.trim()) return;
    try {
      const res = await api.admin.createUnit(selectedCourseId, {
        name: newUnitName.trim(),
        stop_label: newUnitName.trim(),
      });
      setNewUnitName('');
      await loadUnits(selectedCourseId);
      setSelectedUnitId(res.unit.id);
      flashNotice('Yeni ünite eklendi.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Ünite eklenemedi.');
    }
  }

  async function handleDeleteUnit(unitId: number) {
    if (selectedCourseId === null) return;
    if (!window.confirm('Üniteyi ve içindeki tüm kelimeleri silmek istiyor musunuz?')) return;
    try {
      await api.admin.deleteUnit(unitId);
      await loadUnits(selectedCourseId);
      flashNotice('Ünite silindi.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Ünite silinemedi.');
    }
  }

  async function handleCreateWord(e: FormEvent) {
    e.preventDefault();
    if (selectedUnitId === null || !newWordEn.trim() || !newWordTr.trim()) return;
    try {
      await api.admin.createWord(selectedUnitId, {
        english: newWordEn.trim(),
        turkish: newWordTr.trim(),
      });
      setNewWordEn('');
      setNewWordTr('');
      await loadWords(selectedUnitId);
      flashNotice('Kelime eklendi.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Kelime eklenemedi.');
    }
  }

  async function handleBulkImport(e: FormEvent) {
    e.preventDefault();
    if (selectedUnitId === null || !bulkLines.trim()) return;
    try {
      const res = await api.admin.bulkCreateWords(selectedUnitId, bulkLines);
      setBulkLines('');
      await loadWords(selectedUnitId);
      flashNotice(
        `${res.created_count} kelime eklendi${res.skipped_count > 0 ? `, ${res.skipped_count} satır atlandı` : ''}.`,
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Toplu içe aktarma başarısız.');
    }
  }

  async function handleDeleteWord(wordId: number, label?: string) {
    if (!window.confirm(`"${label || 'Bu kelimeyi'}" silmek istiyor musunuz?`)) return;
    try {
      await api.admin.deleteWord(wordId);
      if (selectedUnitId !== null) await loadWords(selectedUnitId);
      if (wordSearchQ.trim()) {
        const res = await api.admin.searchWords(wordSearchQ.trim());
        setWordSearchResults(res.words);
      }
      flashNotice('Kelime silindi.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Kelime silinemedi.');
    }
  }

  async function handleSendAnnouncement(e: FormEvent) {
    e.preventDefault();
    if (!msgSubject.trim() || !msgBody.trim()) {
      setError('Konu ve içerik gereklidir.');
      return;
    }
    if (msgTargetMode === 'single' && !msgRecipientId) {
      setError('Lütfen bir alıcı kullanıcı seçin.');
      return;
    }
    try {
      const res = await api.admin.sendMessage({
        recipient_id: msgTargetMode === 'single' ? Number(msgRecipientId) : null,
        role_filter: msgTargetMode === 'group' ? msgRoleFilter : undefined,
        subject: msgSubject.trim(),
        body: msgBody.trim(),
        message_type: msgType,
      });
      setMsgSubject('');
      setMsgBody('');
      await loadStats();
      flashNotice(`Mesaj ${res.sent_count} kullanıcıya gönderildi.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Mesaj gönderilemedi.');
    }
  }

  return (
    <div className="min-h-screen flex flex-col max-w-[1040px] mx-auto px-4 pb-10">
      <header className="py-4 flex flex-wrap items-center justify-between gap-3 border-b border-[var(--line)]">
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={onBack}
            className="btn-secondary p-2 cursor-pointer"
            aria-label="Haritaya Dön"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
          <div>
            <p className="text-xs font-mono-num text-[var(--ink-muted)] flex items-center gap-1">
              <Shield className="w-3 h-3 text-[var(--accent)]" /> YÖNETİM PANELİ
            </p>
            <h1 className="text-lg font-bold tracking-tight">EnglishBus Kontrol Merkezi</h1>
          </div>
        </div>

        <button
          type="button"
          onClick={() => void handleDownloadInstantBackup()}
          className="btn-secondary px-3 py-1.5 text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
        >
          <Download className="w-3.5 h-3.5" />
          Anlık JSON Yedek
        </button>
      </header>

      {/* Sekmeler */}
      <nav className="flex flex-wrap gap-1.5 py-3 border-b border-[var(--line)]">
        {(
          [
            { id: 'overview', label: 'Genel & Ayarlar', icon: Settings },
            {
              id: 'users',
              label: `Kullanıcılar${stats && stats.pending_approvals > 0 ? ` (${stats.pending_approvals})` : ''}`,
              icon: Users,
            },
            { id: 'content', label: 'Kurs & İçerik', icon: BookOpen },
            { id: 'messages', label: 'Duyuru & Mesaj', icon: Megaphone },
            { id: 'backups', label: 'Yedek & Geri Yükle', icon: HardDrive },
            { id: 'logs', label: 'Loglar & DB', icon: ScrollText },
          ] as const
        ).map((item) => {
          const Icon = item.icon;
          const active = tab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => setTab(item.id)}
              className="px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 border cursor-pointer transition-colors"
              style={
                active
                  ? {
                      backgroundColor: 'var(--ink)',
                      color: 'var(--bg-paper)',
                      borderColor: 'var(--ink)',
                    }
                  : {
                      backgroundColor: 'var(--bg-surface)',
                      color: 'var(--ink-muted)',
                      borderColor: 'var(--line)',
                    }
              }
            >
              <Icon className="w-3.5 h-3.5" />
              {item.label}
            </button>
          );
        })}
      </nav>

      <div className="mt-5 space-y-5">
        {error && (
          <div className="px-3 py-2 rounded-md text-xs border border-[#C81D25]/40 bg-[#C81D25]/10 text-[#C81D25]">
            {error}
          </div>
        )}
        {notice && (
          <div
            className="px-3 py-2 rounded-md text-xs border"
            style={{ borderColor: 'var(--park)', background: 'var(--park-soft)', color: 'var(--park)' }}
          >
            {notice}
          </div>
        )}

        {/* TAB 1: OVERVIEW (8 KART) & SETTINGS */}
        {tab === 'overview' && (
          <div className="space-y-5">
            {stats && (
              <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-3">
                {[
                  { label: 'Toplam Kullanıcı', value: stats.total_users },
                  { label: 'Öğrenciler', value: stats.students_count },
                  { label: 'Öğretmenler', value: stats.teachers_count },
                  { label: 'Onay Bekleyen', value: stats.pending_approvals },
                  { label: 'Kurslar', value: stats.total_courses },
                  { label: 'Üniteler', value: stats.total_units },
                  { label: 'Toplam Kelime', value: stats.total_words },
                  { label: 'Toplam Cümle', value: stats.total_sentences ?? 0 },
                  { label: 'Sistem Mesajları', value: stats.total_messages },
                ].map((card) => (
                  <div key={card.label} className="surface-card p-4">
                    <p className="text-[11px] text-[var(--ink-muted)] font-medium">{card.label}</p>
                    <p className="text-xl font-mono-num font-bold mt-1">{card.value}</p>
                  </div>
                ))}
              </div>
            )}

            <form onSubmit={handleSaveSettings} className="surface-card p-5 space-y-4">
              <h2 className="text-sm font-bold border-b border-[var(--line)] pb-2">
                Sistem Ayarları
              </h2>

              <label className="flex items-start gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={reqApproval}
                  onChange={(e) => setReqApproval(e.target.checked)}
                  className="mt-0.5"
                />
                <div>
                  <p className="text-xs font-semibold">Yeni Öğrenci Kayıtlarında Admin Onayı İste</p>
                  <p className="text-[11px] text-[var(--ink-muted)]">
                    Aktif olduğunda kayıt olan öğrenciler onaylanana kadar giriş yapamaz.
                  </p>
                </div>
              </label>

              <label className="flex items-start gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={maintMode}
                  onChange={(e) => setMaintMode(e.target.checked)}
                  className="mt-0.5"
                />
                <div>
                  <p className="text-xs font-semibold text-[#C81D25]">Bakım Modu</p>
                  <p className="text-[11px] text-[var(--ink-muted)]">
                    Aktifken sadece yöneticiler giriş yapabilir, diğer kullanıcılar bakım mesajı alır.
                  </p>
                </div>
              </label>

              <div>
                <label className="block text-xs text-[var(--ink-muted)] mb-1">Bakım Mesajı</label>
                <input
                  type="text"
                  value={maintMsg}
                  onChange={(e) => setMaintMsg(e.target.value)}
                  className="w-full px-3 py-2 text-xs rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                />
              </div>

              <button
                type="submit"
                disabled={savingSettings}
                className="btn-primary px-4 py-2 text-xs font-semibold cursor-pointer"
              >
                {savingSettings ? 'Kaydediliyor...' : 'Ayarları Kaydet'}
              </button>
            </form>
          </div>
        )}

        {/* TAB 2: USERS */}
        {tab === 'users' && (
          <div className="space-y-4">
            <div className="surface-card p-3 flex flex-wrap gap-2 items-center">
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && void loadUsers()}
                placeholder="Kullanıcı adı veya öğretmen kodu ara..."
                className="flex-1 min-w-[180px] px-3 py-1.5 text-xs rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)]"
              />
              <select
                value={roleFilter}
                onChange={(e) => setRoleFilter(e.target.value)}
                className="px-2.5 py-1.5 text-xs rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)]"
              >
                <option value="all">Tüm Roller</option>
                <option value="student">Öğrenci</option>
                <option value="teacher">Öğretmen</option>
                <option value="admin">Admin</option>
              </select>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="px-2.5 py-1.5 text-xs rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)]"
              >
                <option value="all">Tüm Durumlar</option>
                <option value="pending_approval">Onay Bekleyen</option>
                <option value="approved">Onaylı</option>
                <option value="rejected">Reddedilen</option>
              </select>
              <button
                type="button"
                onClick={() => void loadUsers()}
                className="btn-secondary px-3 py-1.5 text-xs font-semibold cursor-pointer"
              >
                Filtrele
              </button>
            </div>

            <div className="surface-card p-3 overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="border-b border-[var(--line)] text-[var(--ink-muted)]">
                    <th className="py-2 pr-2">Kullanıcı</th>
                    <th className="py-2 px-2">Rol</th>
                    <th className="py-2 px-2">Durum</th>
                    <th className="py-2 px-2">Kod</th>
                    <th className="py-2 px-2">İlerleme</th>
                    <th className="py-2 pl-2 text-right">İşlemler</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => {
                    const isSelf = u.id === currentUser.id;
                    return (
                      <tr key={u.id} className="border-b border-[var(--line)] last:border-none">
                        <td className="py-2.5 pr-2 font-semibold">
                          {u.username}{' '}
                          {isSelf && (
                            <span className="text-[10px] font-mono-num text-[var(--ink-muted)]">
                              (Siz)
                            </span>
                          )}
                        </td>
                        <td className="py-2.5 px-2">
                          <select
                            disabled={isSelf}
                            value={u.role}
                            onChange={(e) =>
                              void handleRoleChange(
                                u.id,
                                e.target.value as 'student' | 'teacher' | 'admin',
                              )
                            }
                            className="px-2 py-1 text-[11px] rounded border border-[var(--line)] bg-[var(--bg-paper)]"
                          >
                            <option value="student">Öğrenci</option>
                            <option value="teacher">Öğretmen</option>
                            <option value="admin">Admin</option>
                          </select>
                        </td>
                        <td className="py-2.5 px-2 font-mono-num">
                          {u.approval_status === 'approved' ? (
                            <span className="text-[var(--park)] font-semibold">Onaylı</span>
                          ) : u.approval_status === 'pending_approval' ? (
                            <span className="text-[var(--brass)] font-semibold">Bekliyor</span>
                          ) : (
                            <span className="text-[#C81D25] font-semibold">Reddedildi</span>
                          )}
                        </td>
                        <td className="py-2.5 px-2 font-mono-num">{u.teacher_code || '—'}</td>
                        <td className="py-2.5 px-2 font-mono-num text-[var(--ink-muted)]">
                          {u.words_learned} gör. / {u.mastered_words} kal.
                        </td>
                        <td className="py-2.5 pl-2">
                          <div className="flex items-center justify-end gap-1.5">
                            {u.approval_status !== 'approved' && (
                              <button
                                type="button"
                                onClick={() => void handleApproveUser(u.id)}
                                className="px-2 py-1 rounded text-[11px] font-semibold text-white cursor-pointer flex items-center gap-1"
                                style={{ background: 'var(--park)' }}
                              >
                                <Check className="w-3 h-3" /> Onayla
                              </button>
                            )}
                            {!isSelf && u.approval_status === 'pending_approval' && (
                              <button
                                type="button"
                                onClick={() => void handleRejectUser(u.id)}
                                className="px-2 py-1 rounded text-[11px] font-semibold text-white bg-[#C81D25] cursor-pointer flex items-center gap-1"
                              >
                                <X className="w-3 h-3" /> Reddet
                              </button>
                            )}
                            <button
                              type="button"
                              onClick={() => void handleResetPassword(u)}
                              className="btn-secondary p-1.5 cursor-pointer"
                              title="Şifre Sıfırla"
                            >
                              <KeyRound className="w-3.5 h-3.5" />
                            </button>
                            {!isSelf && (
                              <button
                                type="button"
                                onClick={() => void handleDeleteUser(u)}
                                className="btn-secondary p-1.5 text-[#C81D25] cursor-pointer"
                                title="Sil"
                              >
                                <Trash2 className="w-3.5 h-3.5" />
                              </button>
                            )}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* TAB 3: CONTENT CRUD + LIVE SEARCH + EDIT */}
        {tab === 'content' && (
          <div className="space-y-4">
            {/* Canlı Kelime Arama */}
            <div className="surface-card p-3.5 space-y-2.5">
              <div className="flex items-center gap-2">
                <Search className="w-4 h-4 text-[var(--ink-muted)]" />
                <input
                  type="text"
                  value={wordSearchQ}
                  onChange={(e) => setWordSearchQ(e.target.value)}
                  placeholder="Tüm kurslarda canlı kelime ara (İngilizce veya Türkçe)..."
                  className="flex-1 px-3 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                />
                {wordSearchQ && (
                  <button
                    type="button"
                    onClick={() => setWordSearchQ('')}
                    className="btn-secondary px-2.5 py-1 text-xs cursor-pointer"
                  >
                    Temizle
                  </button>
                )}
              </div>

              {wordSearchQ.trim() && (
                <div className="max-h-[180px] overflow-y-auto space-y-1 pt-1 border-t border-[var(--line)]">
                  {wordSearching ? (
                    <p className="text-xs text-[var(--ink-muted)]">Aranıyor...</p>
                  ) : wordSearchResults.length === 0 ? (
                    <p className="text-xs text-[var(--ink-muted)]">Eşleşen kelime yok.</p>
                  ) : (
                    wordSearchResults.map((w) => (
                      <div
                        key={w.id}
                        className="px-2.5 py-1.5 rounded border border-[var(--line)] bg-[var(--bg-paper)] flex items-center justify-between gap-2 text-xs"
                      >
                        <div className="min-w-0 truncate">
                          <strong>{w.english}</strong> — {w.turkish}{' '}
                          <span className="text-[11px] font-mono-num text-[var(--ink-muted)]">
                            ({w.course_name} · {w.unit_name})
                          </span>
                        </div>
                        <div className="flex items-center gap-1 shrink-0">
                          <button
                            type="button"
                            onClick={() => openWordEdit(w)}
                            className="btn-secondary p-1 cursor-pointer"
                            title="Düzenle"
                          >
                            <Edit3 className="w-3 h-3" />
                          </button>
                          <button
                            type="button"
                            onClick={() => void handleDeleteWord(w.id, w.english)}
                            className="btn-secondary p-1 text-[#C81D25] cursor-pointer"
                            title="Sil"
                          >
                            <Trash2 className="w-3 h-3" />
                          </button>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {/* Kurslar */}
              <div className="surface-card p-3.5 space-y-3">
                <h2 className="text-xs font-bold uppercase tracking-wide text-[var(--ink-muted)]">
                  1. Kurslar
                </h2>
                <form onSubmit={handleCreateCourse} className="space-y-2">
                  <div className="flex gap-1.5">
                    <input
                      type="text"
                      value={newCourseName}
                      onChange={(e) => setNewCourseName(e.target.value)}
                      placeholder="Kurs adı..."
                      className="flex-1 min-w-0 px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                    />
                    <input
                      type="text"
                      value={newCourseLevel}
                      onChange={(e) => setNewCourseLevel(e.target.value)}
                      placeholder="A1"
                      className="w-12 px-2 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)] text-center"
                    />
                  </div>
                  <button
                    type="submit"
                    className="btn-primary w-full py-1.5 text-xs font-semibold flex items-center justify-center gap-1 cursor-pointer"
                  >
                    <Plus className="w-3.5 h-3.5" /> Kurs Ekle
                  </button>
                </form>

                <div className="space-y-1.5 max-h-[360px] overflow-y-auto">
                  {courses.map((c) => {
                    const active = c.id === selectedCourseId;
                    return (
                      <div
                        key={c.id}
                        className="p-2.5 rounded-lg border flex items-center justify-between gap-2 cursor-pointer"
                        style={
                          active
                            ? { borderColor: 'var(--ink)', background: 'var(--bg-paper)' }
                            : { borderColor: 'var(--line)', background: 'var(--bg-surface)' }
                        }
                        onClick={() => setSelectedCourseId(c.id)}
                      >
                        <div className="min-w-0">
                          <p className="text-xs font-bold truncate">
                            [{c.level}] {c.name}{' '}
                            {!c.is_published && (
                              <span className="text-[10px] text-[#C81D25]">(Taslak)</span>
                            )}
                          </p>
                          <p className="text-[11px] font-mono-num text-[var(--ink-muted)]">
                            {c.unit_count ?? 0} ünite · {c.word_count ?? 0} kelime{' '}
                            {c.lock_units ? '· 🔒' : '· 🔓'}
                          </p>
                        </div>
                        <div className="flex items-center gap-1 shrink-0">
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              openCourseEdit(c);
                            }}
                            className="p-1 text-[var(--ink-muted)] hover:text-[var(--ink)] cursor-pointer"
                            title="Kursu Düzenle"
                          >
                            <Edit3 className="w-3.5 h-3.5" />
                          </button>
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              void handleDeleteCourse(c.id);
                            }}
                            className="p-1 text-[#C81D25] hover:opacity-80 cursor-pointer"
                            title="Kursu Sil"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Üniteler */}
              <div className="surface-card p-3.5 space-y-3">
                <h2 className="text-xs font-bold uppercase tracking-wide text-[var(--ink-muted)]">
                  2. Üniteler / Duraklar
                </h2>
                <form onSubmit={handleCreateUnit} className="space-y-2">
                  <input
                    type="text"
                    disabled={selectedCourseId === null}
                    value={newUnitName}
                    onChange={(e) => setNewUnitName(e.target.value)}
                    placeholder="Ünite adı..."
                    className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                  />
                  <button
                    type="submit"
                    disabled={selectedCourseId === null}
                    className="btn-primary w-full py-1.5 text-xs font-semibold flex items-center justify-center gap-1 cursor-pointer"
                  >
                    <Plus className="w-3.5 h-3.5" /> Ünite Ekle
                  </button>
                </form>

                <div className="space-y-1.5 max-h-[360px] overflow-y-auto">
                  {units.map((u) => {
                    const active = u.id === selectedUnitId;
                    return (
                      <div
                        key={u.id}
                        className="p-2.5 rounded-lg border flex items-center justify-between gap-2 cursor-pointer"
                        style={
                          active
                            ? { borderColor: 'var(--ink)', background: 'var(--bg-paper)' }
                            : { borderColor: 'var(--line)', background: 'var(--bg-surface)' }
                        }
                        onClick={() => setSelectedUnitId(u.id)}
                      >
                        <div className="min-w-0">
                          <p className="text-xs font-bold truncate">
                            {u.order_number}. {u.name}
                          </p>
                          <p className="text-[11px] font-mono-num text-[var(--ink-muted)]">
                            {u.stop_label} · {u.word_count ?? 0} kelime
                          </p>
                        </div>
                        <div className="flex items-center gap-1 shrink-0">
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              openUnitEdit(u);
                            }}
                            className="p-1 text-[var(--ink-muted)] hover:text-[var(--ink)] cursor-pointer"
                            title="Üniteyi Düzenle"
                          >
                            <Edit3 className="w-3.5 h-3.5" />
                          </button>
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              void handleDeleteUnit(u.id);
                            }}
                            className="p-1 text-[#C81D25] hover:opacity-80 cursor-pointer"
                            title="Üniteyi Sil"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Kelimeler + Toplu Ekleme */}
              <div className="surface-card p-3.5 space-y-3">
                <h2 className="text-xs font-bold uppercase tracking-wide text-[var(--ink-muted)]">
                  3. Kelimeler ({words.length})
                </h2>

                <form onSubmit={handleCreateWord} className="space-y-1.5">
                  <div className="grid grid-cols-2 gap-1.5">
                    <input
                      type="text"
                      disabled={selectedUnitId === null}
                      value={newWordEn}
                      onChange={(e) => setNewWordEn(e.target.value)}
                      placeholder="İngilizce"
                      className="px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                    />
                    <input
                      type="text"
                      disabled={selectedUnitId === null}
                      value={newWordTr}
                      onChange={(e) => setNewWordTr(e.target.value)}
                      placeholder="Türkçe"
                      className="px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                    />
                  </div>
                  <button
                    type="submit"
                    disabled={selectedUnitId === null}
                    className="btn-primary w-full py-1.5 text-xs font-semibold cursor-pointer"
                  >
                    Tek Kelime Ekle
                  </button>
                </form>

                <form onSubmit={handleBulkImport} className="space-y-1.5 pt-2 border-t border-[var(--line)]">
                  <label className="block text-[11px] text-[var(--ink-muted)]">
                    Toplu Ekle (satır başı: <code>apple - elma</code>)
                  </label>
                  <textarea
                    rows={3}
                    disabled={selectedUnitId === null}
                    value={bulkLines}
                    onChange={(e) => setBulkLines(e.target.value)}
                    placeholder={'apple - elma\nbook - kitap'}
                    className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)] font-mono-num"
                  />
                  <button
                    type="submit"
                    disabled={selectedUnitId === null}
                    className="btn-secondary w-full py-1.5 text-xs font-semibold cursor-pointer"
                  >
                    Toplu Aktar
                  </button>
                </form>

                <div className="space-y-1 max-h-[220px] overflow-y-auto pt-1">
                  {words.map((w) => (
                    <div
                      key={w.id}
                      className="px-2.5 py-1.5 rounded border border-[var(--line)] bg-[var(--bg-paper)] flex items-center justify-between gap-2 text-xs"
                    >
                      <div className="min-w-0 truncate">
                        <span className="font-semibold">{w.english}</span>
                        <span className="text-[var(--ink-muted)]"> — {w.turkish}</span>
                      </div>
                      <div className="flex items-center gap-1 shrink-0">
                        <button
                          type="button"
                          onClick={() => openWordEdit(w)}
                          className="text-[var(--ink-muted)] hover:text-[var(--ink)] p-0.5 cursor-pointer"
                          title="Kelimeyi Düzenle"
                        >
                          <Edit3 className="w-3 h-3" />
                        </button>
                        <button
                          type="button"
                          onClick={() => void handleDeleteWord(w.id, w.english)}
                          className="text-[#C81D25] p-0.5 cursor-pointer"
                          title="Kelimeyi Sil"
                        >
                          <Trash2 className="w-3 h-3" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Saf B Statik Cümle Havuzu */}
            <div className="surface-card p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--line)] pb-2">
                <div>
                  <h2 className="text-sm font-bold">
                    4. Cümle Pratiği Havuzu ({sentencesTotal} cümle)
                  </h2>
                  <p className="text-[11px] text-[var(--ink-muted)]">
                    Öğrenciler listedeki gerekli kelimelerin tamamında en az 5 tekrara ulaştığında
                    ilgili cümle otomatik açılır.
                  </p>
                </div>
                <div className="flex items-center gap-1.5">
                  <input
                    type="text"
                    value={sentenceSearchQ}
                    onChange={(e) => setSentenceSearchQ(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' && selectedCourseId !== null) {
                        void loadSentences(selectedCourseId, sentenceSearchQ);
                      }
                    }}
                    placeholder="Cümle ara..."
                    className="px-2.5 py-1 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                  />
                  <button
                    type="button"
                    disabled={selectedCourseId === null}
                    onClick={() =>
                      selectedCourseId !== null &&
                      void loadSentences(selectedCourseId, sentenceSearchQ)
                    }
                    className="btn-secondary px-2.5 py-1 text-xs font-semibold cursor-pointer"
                  >
                    Ara
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <form onSubmit={handleCreateSentence} className="space-y-1.5">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
                    <input
                      type="text"
                      disabled={selectedCourseId === null}
                      value={newSentEn}
                      onChange={(e) => setNewSentEn(e.target.value)}
                      placeholder="İngilizce (örn: I want water.)"
                      className="px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                    />
                    <input
                      type="text"
                      disabled={selectedCourseId === null}
                      value={newSentTr}
                      onChange={(e) => setNewSentTr(e.target.value)}
                      placeholder="Türkçe (örn: Su istiyorum.)"
                      className="px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                    />
                  </div>
                  <button
                    type="submit"
                    disabled={selectedCourseId === null}
                    className="btn-primary px-3 py-1.5 text-xs font-semibold cursor-pointer"
                  >
                    Tek Cümle Ekle
                  </button>
                </form>

                <form onSubmit={handleBulkSentences} className="space-y-1.5">
                  <textarea
                    rows={2}
                    disabled={selectedCourseId === null}
                    value={bulkSentences}
                    onChange={(e) => setBulkSentences(e.target.value)}
                    placeholder={'Toplu Ekle: I want water. - Su istiyorum.\nGo home. - Eve git.'}
                    className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)] font-mono-num"
                  />
                  <button
                    type="submit"
                    disabled={selectedCourseId === null}
                    className="btn-secondary px-3 py-1.5 text-xs font-semibold cursor-pointer"
                  >
                    Toplu Cümle Aktar
                  </button>
                </form>
              </div>

              <div className="max-h-[260px] overflow-y-auto space-y-1 pt-1">
                {sentences.map((s) => (
                  <div
                    key={s.id}
                    className="px-2.5 py-2 rounded border border-[var(--line)] bg-[var(--bg-paper)] flex items-center justify-between gap-2 text-xs"
                  >
                    <div className="min-w-0">
                      <p className="truncate">
                        <strong>{s.english}</strong>{' '}
                        <span className="text-[var(--ink-muted)]">— {s.turkish}</span>
                      </p>
                      <p className="text-[10px] font-mono-num text-[var(--ink-muted)] truncate">
                        Gerekli kelimeler: {s.required_words || '—'} · Görsel anahtar:{' '}
                        {s.key_word || '—'}
                      </p>
                    </div>
                    <div className="flex items-center gap-1 shrink-0">
                      <button
                        type="button"
                        onClick={() => openSentenceEdit(s)}
                        className="btn-secondary p-1 cursor-pointer"
                        title="Cümleyi Düzenle"
                      >
                        <Edit3 className="w-3 h-3" />
                      </button>
                      <button
                        type="button"
                        onClick={() => void handleDeleteSentence(s.id, s.english)}
                        className="btn-secondary p-1 text-[#C81D25] cursor-pointer"
                        title="Cümleyi Sil"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    </div>
                  </div>
                ))}
                {sentences.length < sentencesTotal && selectedCourseId !== null && (
                  <button
                    type="button"
                    disabled={sentencesLoadingMore}
                    onClick={() => void loadSentences(selectedCourseId, sentenceSearchQ, true)}
                    className="btn-secondary w-full py-1.5 text-xs font-semibold cursor-pointer mt-2"
                  >
                    {sentencesLoadingMore
                      ? 'Yükleniyor...'
                      : `Daha Fazla Göster (${sentences.length} / ${sentencesTotal})`}
                  </button>
                )}
              </div>
            </div>
          </div>
        )}

        {/* TAB 4: ANNOUNCEMENTS & SINGLE USER MESSAGES */}
        {tab === 'messages' && (
          <form onSubmit={handleSendAnnouncement} className="surface-card p-5 space-y-4 max-w-[580px]">
            <h2 className="text-sm font-bold border-b border-[var(--line)] pb-2">
              Sistem Duyurusu & Tekil Mesaj
            </h2>

            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setMsgTargetMode('group')}
                className="py-1.5 text-xs font-semibold rounded border cursor-pointer"
                style={
                  msgTargetMode === 'group'
                    ? { backgroundColor: 'var(--ink)', color: 'var(--bg-paper)', borderColor: 'var(--ink)' }
                    : { borderColor: 'var(--line-strong)', color: 'var(--ink-muted)' }
                }
              >
                Toplu Grup
              </button>
              <button
                type="button"
                onClick={() => setMsgTargetMode('single')}
                className="py-1.5 text-xs font-semibold rounded border cursor-pointer"
                style={
                  msgTargetMode === 'single'
                    ? { backgroundColor: 'var(--ink)', color: 'var(--bg-paper)', borderColor: 'var(--ink)' }
                    : { borderColor: 'var(--line-strong)', color: 'var(--ink-muted)' }
                }
              >
                Tekil Kullanıcı
              </button>
            </div>

            {msgTargetMode === 'group' ? (
              <div>
                <label className="block text-xs text-[var(--ink-muted)] mb-1">Hedef Grup</label>
                <select
                  value={msgRoleFilter}
                  onChange={(e) =>
                    setMsgRoleFilter(e.target.value as 'all' | 'student' | 'teacher' | 'admin')
                  }
                  className="w-full px-3 py-2 text-xs rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                >
                  <option value="all">Tüm Onaylı Kullanıcılar</option>
                  <option value="student">Sadece Öğrenciler</option>
                  <option value="teacher">Sadece Öğretmenler</option>
                  <option value="admin">Sadece Yöneticiler</option>
                </select>
              </div>
            ) : (
              <div>
                <label className="block text-xs text-[var(--ink-muted)] mb-1">Alıcı Kullanıcı</label>
                <select
                  value={msgRecipientId}
                  onChange={(e) => setMsgRecipientId(e.target.value)}
                  className="w-full px-3 py-2 text-xs rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                >
                  <option value="">-- Kullanıcı Seçin --</option>
                  {users.map((u) => (
                    <option key={u.id} value={String(u.id)}>
                      {u.username} ({u.role})
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div>
              <label className="block text-xs text-[var(--ink-muted)] mb-1">Mesaj Tipi</label>
              <select
                value={msgType}
                onChange={(e) => setMsgType(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)]"
              >
                <option value="announcement">Duyuru</option>
                <option value="info">Bilgi</option>
                <option value="success">Başarı / Tebrik</option>
                <option value="warning">Uyarı</option>
              </select>
            </div>

            <div>
              <label className="block text-xs text-[var(--ink-muted)] mb-1">Başlık</label>
              <input
                type="text"
                value={msgSubject}
                onChange={(e) => setMsgSubject(e.target.value)}
                placeholder="Örn: Yeni A2 Kursu Yayında!"
                className="w-full px-3 py-2 text-xs rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)]"
              />
            </div>

            <div>
              <label className="block text-xs text-[var(--ink-muted)] mb-1">Mesaj İçeriği</label>
              <textarea
                rows={4}
                value={msgBody}
                onChange={(e) => setMsgBody(e.target.value)}
                placeholder="Duyuru metnini yazın..."
                className="w-full px-3 py-2 text-xs rounded-lg border border-[var(--line-strong)] bg-[var(--bg-paper)]"
              />
            </div>

            <button type="submit" className="btn-primary px-4 py-2 text-xs font-semibold cursor-pointer">
              Mesajı Gönder
            </button>
          </form>
        )}

        {/* TAB 5: BACKUPS & MERGE RESTORE */}
        {tab === 'backups' && (
          <div className="space-y-4">
            <div className="surface-card p-4 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-sm font-bold">Sunucu Yedekleri & Güvenli Geri Yükleme</h2>
                <p className="text-xs text-[var(--ink-muted)]">
                  Merge Restore modu mevcut kullanıcı hesaplarını silmeden eksik kurs, ünite, kelime ve
                  ilerlemeleri geri yükler.
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => void handleCreateServerBackup()}
                  className="btn-primary px-3 py-1.5 text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
                >
                  <Plus className="w-3.5 h-3.5" /> Sunucuda Yedek Oluştur
                </button>
                <label className="btn-secondary px-3 py-1.5 text-xs font-semibold flex items-center gap-1.5 cursor-pointer">
                  <Upload className="w-3.5 h-3.5" /> JSON Yükle & Geri Yükle
                  <input
                    type="file"
                    accept="application/json,.json"
                    className="hidden"
                    onChange={(e) => void handleUploadRestoreFile(e)}
                  />
                </label>
              </div>
            </div>

            <div className="surface-card p-3 overflow-x-auto">
              {backups.length === 0 ? (
                <p className="text-xs text-[var(--ink-muted)] py-6 text-center">
                  Henüz sunucuda kayıtlı yedek yok. "Sunucuda Yedek Oluştur" butonunu kullanabilirsiniz.
                </p>
              ) : (
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-[var(--line)] text-[var(--ink-muted)]">
                      <th className="py-2 pr-2">Dosya</th>
                      <th className="py-2 px-2">Tarih</th>
                      <th className="py-2 px-2">Kullanıcı / Boyut</th>
                      <th className="py-2 px-2">Durum</th>
                      <th className="py-2 pl-2 text-right">İşlemler</th>
                    </tr>
                  </thead>
                  <tbody>
                    {backups.map((b) => (
                      <tr key={b.id} className="border-b border-[var(--line)] last:border-none">
                        <td className="py-2.5 pr-2 font-mono-num font-semibold">{b.filename}</td>
                        <td className="py-2.5 px-2 font-mono-num text-[var(--ink-muted)]">
                          {b.created_at ? new Date(b.created_at).toLocaleString('tr-TR') : '—'}
                        </td>
                        <td className="py-2.5 px-2 font-mono-num">
                          {b.user_count} kull. · {(b.file_size_bytes / 1024).toFixed(1)} KB
                        </td>
                        <td className="py-2.5 px-2 font-mono-num">
                          {b.exists ? (
                            <span className="text-[var(--park)] font-semibold">
                              Hazır {b.restored_at ? '· Geri Yüklendi' : ''}
                            </span>
                          ) : (
                            <span className="text-[#C81D25]">Dosya Yok</span>
                          )}
                        </td>
                        <td className="py-2.5 pl-2">
                          <div className="flex items-center justify-end gap-1.5">
                            <button
                              type="button"
                              disabled={!b.exists}
                              onClick={() => void handlePreviewBackup(b.id)}
                              className="btn-secondary p-1.5 cursor-pointer"
                              title="Önizle"
                            >
                              <Eye className="w-3.5 h-3.5" />
                            </button>
                            <button
                              type="button"
                              disabled={!b.exists}
                              onClick={() => void handleRestoreBackup(b)}
                              className="btn-secondary px-2 py-1 text-[11px] font-semibold flex items-center gap-1 cursor-pointer"
                              title="Merge Geri Yükle"
                            >
                              <RotateCcw className="w-3 h-3 text-[var(--park)]" /> Geri Yükle
                            </button>
                            <button
                              type="button"
                              disabled={!b.exists}
                              onClick={() => void api.admin.backups.downloadById(b.id, b.filename)}
                              className="btn-secondary p-1.5 cursor-pointer"
                              title="İndir"
                            >
                              <Download className="w-3.5 h-3.5" />
                            </button>
                            <button
                              type="button"
                              onClick={() => void handleDeleteBackup(b)}
                              className="btn-secondary p-1.5 text-[#C81D25] cursor-pointer"
                              title="Sil"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </div>
        )}

        {/* TAB 6: ADMIN LOGS & READ-ONLY DB VIEWER */}
        {tab === 'logs' && (
          <div className="space-y-5">
            <section className="surface-card p-4 space-y-3">
              <div className="flex items-center gap-2">
                <ScrollText className="w-4 h-4 text-[var(--accent)]" />
                <h2 className="text-sm font-bold">Admin İşlem Logları (Son 50)</h2>
              </div>
              {logs.length === 0 ? (
                <p className="text-xs text-[var(--ink-muted)]">Henüz kayıtlı işlem yok.</p>
              ) : (
                <div className="overflow-x-auto max-h-[260px] overflow-y-auto">
                  <table className="w-full text-left border-collapse text-xs">
                    <thead>
                      <tr className="border-b border-[var(--line)] text-[var(--ink-muted)]">
                        <th className="py-1.5 pr-2">Tarih</th>
                        <th className="py-1.5 px-2">Admin</th>
                        <th className="py-1.5 px-2">İşlem</th>
                        <th className="py-1.5 px-2">Hedef</th>
                        <th className="py-1.5 pl-2">Detay</th>
                      </tr>
                    </thead>
                    <tbody>
                      {logs.map((l) => (
                        <tr key={l.id} className="border-b border-[var(--line)] last:border-none">
                          <td className="py-1.5 pr-2 font-mono-num text-[var(--ink-muted)]">
                            {l.created_at ? new Date(l.created_at).toLocaleString('tr-TR') : '—'}
                          </td>
                          <td className="py-1.5 px-2 font-semibold">{l.admin_username}</td>
                          <td className="py-1.5 px-2 font-mono-num">{l.action}</td>
                          <td className="py-1.5 px-2">{l.target_name}</td>
                          <td className="py-1.5 pl-2 text-[var(--ink-muted)] font-mono-num">
                            {l.details || '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            <section className="surface-card p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Database className="w-4 h-4 text-[var(--park)]" />
                  <h2 className="text-sm font-bold">Salt-Okunur Veritabanı Görüntüleyici</h2>
                </div>
                <select
                  value={selectedTable}
                  onChange={(e) => {
                    const tbl = e.target.value;
                    setSelectedTable(tbl);
                    void loadLogsAndDb(tbl);
                  }}
                  className="px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                >
                  {dbTables.map((t) => (
                    <option key={t.name} value={t.name}>
                      {t.name} ({t.row_count} satır)
                    </option>
                  ))}
                </select>
              </div>

              {dbRows && (
                <div className="overflow-x-auto max-h-[300px] overflow-y-auto">
                  <table className="w-full text-left border-collapse text-[11px] font-mono-num">
                    <thead>
                      <tr className="border-b border-[var(--line)] text-[var(--ink-muted)]">
                        {dbRows.columns.map((col) => (
                          <th key={col} className="py-1.5 px-2 whitespace-nowrap">
                            {col}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {dbRows.rows.map((row, idx) => (
                        <tr key={idx} className="border-b border-[var(--line)] last:border-none">
                          {dbRows.columns.map((col) => (
                            <td key={col} className="py-1.5 px-2 max-w-[200px] truncate">
                              {row[col] === null || row[col] === undefined ? '—' : String(row[col])}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </div>
        )}
      </div>

      {/* Düzenleme Modalı (Kurs / Ünite / Kelime) */}
      {editModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/55"
          onClick={() => setEditModal(null)}
        >
          <form
            onSubmit={handleEditSubmit}
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-[440px] surface-card p-5 space-y-3"
          >
            <div className="flex items-center justify-between border-b border-[var(--line)] pb-2">
              <h3 className="text-sm font-bold">
                {editModal.kind === 'course'
                  ? 'Kursu Düzenle'
                  : editModal.kind === 'unit'
                    ? 'Üniteyi Düzenle'
                    : editModal.kind === 'sentence'
                      ? 'Cümleyi Düzenle'
                      : 'Kelimeyi Düzenle'}
              </h3>
              <button
                type="button"
                onClick={() => setEditModal(null)}
                className="btn-secondary p-1 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {editModal.kind === 'course' && (
              <>
                <div>
                  <label className="block text-xs text-[var(--ink-muted)] mb-1">Kurs Adı</label>
                  <input
                    type="text"
                    required
                    value={String(editForm.name || '')}
                    onChange={(e) => setEditForm({ ...editForm, name: e.target.value })}
                    className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="block text-xs text-[var(--ink-muted)] mb-1">Seviye</label>
                    <input
                      type="text"
                      value={String(editForm.level || 'A1')}
                      onChange={(e) => setEditForm({ ...editForm, level: e.target.value })}
                      className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-[var(--ink-muted)] mb-1">Sıra No</label>
                    <input
                      type="number"
                      min={1}
                      value={Number(editForm.order_number || 1)}
                      onChange={(e) =>
                        setEditForm({ ...editForm, order_number: Number(e.target.value) })
                      }
                      className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs text-[var(--ink-muted)] mb-1">Açıklama</label>
                  <textarea
                    rows={2}
                    value={String(editForm.description || '')}
                    onChange={(e) => setEditForm({ ...editForm, description: e.target.value })}
                    className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                  />
                </div>
                <label className="flex items-center gap-2 text-xs cursor-pointer">
                  <input
                    type="checkbox"
                    checked={Boolean(editForm.lock_units)}
                    onChange={(e) => setEditForm({ ...editForm, lock_units: e.target.checked })}
                  />
                  <span>Üniteleri sırayla kilitle (lock_units)</span>
                </label>
                <label className="flex items-center gap-2 text-xs cursor-pointer">
                  <input
                    type="checkbox"
                    checked={Boolean(editForm.is_published)}
                    onChange={(e) => setEditForm({ ...editForm, is_published: e.target.checked })}
                  />
                  <span>Yayında (is_published)</span>
                </label>
              </>
            )}

            {editModal.kind === 'unit' && (
              <>
                <div>
                  <label className="block text-xs text-[var(--ink-muted)] mb-1">Ünite Adı</label>
                  <input
                    type="text"
                    required
                    value={String(editForm.name || '')}
                    onChange={(e) => setEditForm({ ...editForm, name: e.target.value })}
                    className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                  />
                </div>
                <div>
                  <label className="block text-xs text-[var(--ink-muted)] mb-1">Durak Etiketi</label>
                  <input
                    type="text"
                    value={String(editForm.stop_label || '')}
                    onChange={(e) => setEditForm({ ...editForm, stop_label: e.target.value })}
                    className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                  />
                </div>
                <div>
                  <label className="block text-xs text-[var(--ink-muted)] mb-1">Sıra No</label>
                  <input
                    type="number"
                    min={1}
                    value={Number(editForm.order_number || 1)}
                    onChange={(e) =>
                      setEditForm({ ...editForm, order_number: Number(e.target.value) })
                    }
                    className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                  />
                </div>
              </>
            )}

            {editModal.kind === 'word' && (
              <>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="block text-xs text-[var(--ink-muted)] mb-1">İngilizce</label>
                    <input
                      type="text"
                      required
                      value={String(editForm.english || '')}
                      onChange={(e) => setEditForm({ ...editForm, english: e.target.value })}
                      className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-[var(--ink-muted)] mb-1">Türkçe</label>
                    <input
                      type="text"
                      required
                      value={String(editForm.turkish || '')}
                      onChange={(e) => setEditForm({ ...editForm, turkish: e.target.value })}
                      className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs text-[var(--ink-muted)] mb-1">Görsel URL</label>
                  <input
                    type="text"
                    value={String(editForm.image_url || '')}
                    onChange={(e) => setEditForm({ ...editForm, image_url: e.target.value })}
                    placeholder="/assets/..."
                    className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="block text-xs text-[var(--ink-muted)] mb-1">EN Ses URL</label>
                    <input
                      type="text"
                      value={String(editForm.audio_en_url || '')}
                      onChange={(e) => setEditForm({ ...editForm, audio_en_url: e.target.value })}
                      className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-[var(--ink-muted)] mb-1">TR Ses URL</label>
                    <input
                      type="text"
                      value={String(editForm.audio_tr_url || '')}
                      onChange={(e) => setEditForm({ ...editForm, audio_tr_url: e.target.value })}
                      className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs text-[var(--ink-muted)] mb-1">Sıra No</label>
                  <input
                    type="number"
                    min={1}
                    value={Number(editForm.order_number || 1)}
                    onChange={(e) =>
                      setEditForm({ ...editForm, order_number: Number(e.target.value) })
                    }
                    className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                  />
                </div>
              </>
            )}

            {editModal.kind === 'sentence' && (
              <>
                <div>
                  <label className="block text-xs text-[var(--ink-muted)] mb-1">İngilizce Cümle</label>
                  <input
                    type="text"
                    required
                    value={String(editForm.english || '')}
                    onChange={(e) => setEditForm({ ...editForm, english: e.target.value })}
                    className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                  />
                </div>
                <div>
                  <label className="block text-xs text-[var(--ink-muted)] mb-1">Türkçe Anlamı</label>
                  <input
                    type="text"
                    required
                    value={String(editForm.turkish || '')}
                    onChange={(e) => setEditForm({ ...editForm, turkish: e.target.value })}
                    className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                  />
                </div>
                <div>
                  <label className="block text-xs text-[var(--ink-muted)] mb-1">
                    Gerekli Kelimeler (virgülle, boş bırakılırsa otomatik çıkarılır)
                  </label>
                  <input
                    type="text"
                    value={String(editForm.required_words || '')}
                    onChange={(e) => setEditForm({ ...editForm, required_words: e.target.value })}
                    className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)] font-mono-num"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="block text-xs text-[var(--ink-muted)] mb-1">Görsel Anahtar Kelime</label>
                    <input
                      type="text"
                      value={String(editForm.key_word || '')}
                      onChange={(e) => setEditForm({ ...editForm, key_word: e.target.value })}
                      className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-[var(--ink-muted)] mb-1">Görsel URL</label>
                    <input
                      type="text"
                      value={String(editForm.image_url || '')}
                      onChange={(e) => setEditForm({ ...editForm, image_url: e.target.value })}
                      className="w-full px-2.5 py-1.5 text-xs rounded border border-[var(--line-strong)] bg-[var(--bg-paper)]"
                    />
                  </div>
                </div>
              </>
            )}

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setEditModal(null)}
                className="btn-secondary px-3 py-1.5 text-xs font-medium cursor-pointer"
              >
                İptal
              </button>
              <button type="submit" className="btn-primary px-4 py-1.5 text-xs font-semibold cursor-pointer">
                Kaydet
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Yedek Önizleme Modalı */}
      {backupPreview && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/55"
          onClick={() => setBackupPreview(null)}
        >
          <div
            className="w-full max-w-[400px] surface-card p-5 space-y-3"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-[var(--line)] pb-2">
              <h3 className="text-sm font-bold">Yedek Önizleme</h3>
              <button
                type="button"
                onClick={() => setBackupPreview(null)}
                className="btn-secondary p-1 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="space-y-1.5 text-xs font-mono-num">
              <p>Dosya: {backupPreview.filename}</p>
              <p>Kullanıcılar: {backupPreview.users_count}</p>
              <p>Kurslar: {backupPreview.courses_count}</p>
              <p>Üniteler: {backupPreview.units_count}</p>
              <p>Kelimeler: {backupPreview.words_count}</p>
              <p>Cümleler: {backupPreview.sentences_count ?? 0}</p>
              <p>İlerleme Kaydı: {backupPreview.progress_count}</p>
              <p className="text-[var(--ink-muted)]">
                Örnek Kullanıcılar: {backupPreview.sample_users.join(', ') || '—'}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
