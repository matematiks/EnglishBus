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
  AuthResponse,
  CourseStatsResponse,
  CourseSummary,
  CourseTierWordsResponse,
  CourseUnitsResponse,
  InboxResponse,
  PracticeCompleteResponse,
  PracticeSentencesResponse,
  RegisterResponse,
  StudentGoalItem,
  StudyCompleteResponse,
  StudyStartResponse,
  SystemSettings,
  TeacherLeaderboardItem,
  TeacherNoteItem,
  TeacherStudentDetailResponse,
  TeacherStudentsResponse,
  TeacherWeeklyTrendResponse,
  UserMe,
  UserSettings,
  WordTierKey,
} from '../types/api';

const TOKEN_KEY = 'englishbus_v3_token';

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

type UnauthorizedHandler = () => void;
let onUnauthorized: UnauthorizedHandler | null = null;

export function setUnauthorizedHandler(handler: UnauthorizedHandler): void {
  onUnauthorized = handler;
}

async function request<T>(
  path: string,
  options: {
    method?: string;
    body?: unknown;
    skipAuthRedirect?: boolean;
  } = {},
): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };

  const token = getStoredToken();
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(path, {
    method: options.method ?? 'GET',
    headers,
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  });

  let payload: Record<string, unknown> | null = null;
  try {
    payload = await res.json();
  } catch {
    payload = null;
  }

  if (!res.ok) {
    if (res.status === 401 && !options.skipAuthRedirect && onUnauthorized) {
      onUnauthorized();
    }
    const detail =
      (payload && typeof payload.detail === 'string' && payload.detail) ||
      `İstek başarısız (${res.status})`;
    throw new ApiError(detail, res.status);
  }

  return payload as T;
}

export const api = {
  auth: {
    login(username: string, password: string) {
      return request<AuthResponse>('/api/auth/login', {
        method: 'POST',
        body: { username, password },
        skipAuthRedirect: true,
      });
    },
    register(
      username: string,
      password: string,
      role: 'student' | 'teacher' = 'student',
      teacherCode?: string,
    ) {
      return request<RegisterResponse>('/api/auth/register', {
        method: 'POST',
        body: {
          username,
          password,
          role,
          teacher_code: teacherCode?.trim() || null,
        },
        skipAuthRedirect: true,
      });
    },
    me() {
      return request<UserMe>('/api/auth/me');
    },
  },
  courses: {
    list() {
      return request<{ courses: CourseSummary[] }>('/api/courses');
    },
    units(courseId: number) {
      return request<CourseUnitsResponse>(`/api/courses/${courseId}/units`);
    },
    stats(courseId: number) {
      return request<CourseStatsResponse>(`/api/courses/${courseId}/stats`);
    },
    wordsByTier(courseId: number, tier: WordTierKey) {
      return request<CourseTierWordsResponse>(
        `/api/courses/${courseId}/words-by-tier?tier=${tier}`,
      );
    },
  },
  study: {
    start(courseId: number, unitId: number | null = null) {
      return request<StudyStartResponse>('/api/study/start', {
        method: 'POST',
        body: { course_id: courseId, unit_id: unitId },
      });
    },
    complete(
      courseId: number,
      completedWordIds: number[],
      expectedStep: number | null = null,
      unitId: number | null = null,
    ) {
      return request<StudyCompleteResponse>('/api/study/complete', {
        method: 'POST',
        body: {
          course_id: courseId,
          completed_word_ids: completedWordIds,
          expected_step: expectedStep,
          unit_id: unitId,
        },
      });
    },
    reset(courseId: number, password: string) {
      return request<{ status: string; message: string }>('/api/study/reset', {
        method: 'POST',
        body: { course_id: courseId, password },
        skipAuthRedirect: true,
      });
    },
  },
  practice: {
    sentences(courseId: number, limit = 8, excludeIds?: number[]) {
      return request<PracticeSentencesResponse>('/api/practice/sentences', {
        method: 'POST',
        body: {
          course_id: courseId,
          limit,
          exclude_ids: excludeIds ?? [],
        },
      });
    },
    complete(courseId: number, completedSentenceIds: number[]) {
      return request<PracticeCompleteResponse>('/api/practice/sentences/complete', {
        method: 'POST',
        body: {
          course_id: courseId,
          completed_sentence_ids: completedSentenceIds,
        },
      });
    },
  },
  messages: {
    inbox() {
      return request<InboxResponse>('/api/messages/inbox');
    },
    markRead(messageId: number) {
      return request<{ status: string; id: number; read_at: string | null }>(
        `/api/messages/${messageId}/read`,
        { method: 'POST' },
      );
    },
    readAll() {
      return request<{ status: string; marked_count: number }>('/api/messages/read-all', {
        method: 'POST',
      });
    },
  },
  settings: {
    get() {
      return request<UserSettings>('/api/user/settings');
    },
    update(payload: Partial<UserSettings>) {
      return request<UserSettings>('/api/user/settings', {
        method: 'PATCH',
        body: payload,
      });
    },
  },
  teacher: {
    students(filters?: { status?: string; search?: string }) {
      const params = new URLSearchParams();
      if (filters?.status && filters.status !== 'all') params.set('status', filters.status);
      if (filters?.search?.trim()) params.set('search', filters.search.trim());
      const q = params.toString();
      return request<TeacherStudentsResponse>(`/api/teacher/students${q ? `?${q}` : ''}`);
    },
    weeklyTrend() {
      return request<TeacherWeeklyTrendResponse>('/api/teacher/weekly-trend');
    },
    leaderboard(limit = 10) {
      return request<{ leaderboard: TeacherLeaderboardItem[] }>(
        `/api/teacher/leaderboard?limit=${limit}`,
      );
    },
    studentDetail(studentId: number) {
      return request<TeacherStudentDetailResponse>(`/api/teacher/students/${studentId}`);
    },
    createNote(studentId: number, note: string) {
      return request<{ status: string; note: TeacherNoteItem }>('/api/teacher/notes', {
        method: 'POST',
        body: { student_id: studentId, note },
      });
    },
    deleteNote(noteId: number) {
      return request<{ status: string; deleted_id: number }>(`/api/teacher/notes/${noteId}`, {
        method: 'DELETE',
      });
    },
    createGoal(payload: { student_id: number; title: string; target_words: number; deadline?: string | null }) {
      return request<{ status: string; goal: StudentGoalItem }>('/api/teacher/goals', {
        method: 'POST',
        body: payload,
      });
    },
    toggleGoal(goalId: number) {
      return request<{ status: string; goal: { id: number; is_completed: boolean } }>(
        `/api/teacher/goals/${goalId}/toggle`,
        { method: 'PATCH' },
      );
    },
    deleteGoal(goalId: number) {
      return request<{ status: string; deleted_id: number }>(`/api/teacher/goals/${goalId}`, {
        method: 'DELETE',
      });
    },
    sendMessage(payload: { recipient_id?: number | null; subject: string; body: string }) {
      return request<{ status: string; sent_count: number }>('/api/teacher/messages/send', {
        method: 'POST',
        body: payload,
      });
    },
  },
  admin: {
    stats() {
      return request<AdminStatsResponse>('/api/admin/stats');
    },
    updateSettings(payload: Partial<SystemSettings>) {
      return request<{ status: string; settings: SystemSettings }>('/api/admin/settings', {
        method: 'PUT',
        body: payload,
      });
    },
    users(filters?: { role?: string; approval_status?: string; search?: string }) {
      const params = new URLSearchParams();
      if (filters?.role && filters.role !== 'all') params.set('role', filters.role);
      if (filters?.approval_status && filters.approval_status !== 'all') {
        params.set('approval_status', filters.approval_status);
      }
      if (filters?.search?.trim()) params.set('search', filters.search.trim());
      const q = params.toString();
      return request<{ users: AdminUserItem[] }>(`/api/admin/users${q ? `?${q}` : ''}`);
    },
    approveUser(userId: number) {
      return request<{ status: string; user: AdminUserItem }>(
        `/api/admin/users/${userId}/approve`,
        { method: 'POST' },
      );
    },
    rejectUser(userId: number) {
      return request<{ status: string; user: AdminUserItem }>(
        `/api/admin/users/${userId}/reject`,
        { method: 'POST' },
      );
    },
    updateUserRole(userId: number, role: 'student' | 'teacher' | 'admin') {
      return request<{ status: string; user: AdminUserItem }>(`/api/admin/users/${userId}/role`, {
        method: 'PUT',
        body: { role },
      });
    },
    resetUserPassword(userId: number, newPassword: string) {
      return request<{ status: string; message: string }>(
        `/api/admin/users/${userId}/reset-password`,
        {
          method: 'POST',
          body: { new_password: newPassword },
        },
      );
    },
    deleteUser(userId: number) {
      return request<{ status: string; deleted_id: number }>(`/api/admin/users/${userId}`, {
        method: 'DELETE',
      });
    },
    courses() {
      return request<{ courses: AdminCourseItem[] }>('/api/admin/courses');
    },
    createCourse(payload: {
      name: string;
      level: string;
      description?: string;
      lock_units?: boolean;
      is_published?: boolean;
    }) {
      return request<{ status: string; course: AdminCourseItem }>('/api/admin/courses', {
        method: 'POST',
        body: payload,
      });
    },
    updateCourse(courseId: number, payload: Partial<AdminCourseItem>) {
      return request<{ status: string; course: AdminCourseItem }>(
        `/api/admin/courses/${courseId}`,
        {
          method: 'PUT',
          body: payload,
        },
      );
    },
    deleteCourse(courseId: number) {
      return request<{ status: string; deleted_id: number }>(`/api/admin/courses/${courseId}`, {
        method: 'DELETE',
      });
    },
    units(courseId: number) {
      return request<{ units: AdminUnitItem[] }>(`/api/admin/courses/${courseId}/units`);
    },
    createUnit(courseId: number, payload: { name: string; stop_label?: string }) {
      return request<{ status: string; unit: AdminUnitItem }>(
        `/api/admin/courses/${courseId}/units`,
        {
          method: 'POST',
          body: payload,
        },
      );
    },
    updateUnit(unitId: number, payload: Partial<AdminUnitItem>) {
      return request<{ status: string; unit: AdminUnitItem }>(`/api/admin/units/${unitId}`, {
        method: 'PUT',
        body: payload,
      });
    },
    deleteUnit(unitId: number) {
      return request<{ status: string; deleted_id: number }>(`/api/admin/units/${unitId}`, {
        method: 'DELETE',
      });
    },
    words(unitId: number) {
      return request<{ words: AdminWordItem[] }>(`/api/admin/units/${unitId}/words`);
    },
    createWord(
      unitId: number,
      payload: {
        english: string;
        turkish: string;
        image_url?: string | null;
        audio_en_url?: string | null;
        audio_tr_url?: string | null;
        order_number?: number;
      },
    ) {
      return request<{ status: string; word: AdminWordItem }>(
        `/api/admin/units/${unitId}/words`,
        {
          method: 'POST',
          body: payload,
        },
      );
    },
    bulkCreateWords(unitId: number, linesText: string) {
      return request<{
        status: string;
        created_count: number;
        skipped_count: number;
        skipped_lines: string[];
        words: AdminWordItem[];
      }>(`/api/admin/units/${unitId}/words/bulk`, {
        method: 'POST',
        body: { lines_text: linesText },
      });
    },
    updateWord(
      wordId: number,
      payload: Partial<{
        english: string;
        turkish: string;
        image_url: string | null;
        audio_en_url: string | null;
        audio_tr_url: string | null;
        order_number: number;
      }>,
    ) {
      return request<{ status: string; word: AdminWordItem }>(`/api/admin/words/${wordId}`, {
        method: 'PUT',
        body: payload,
      });
    },
    deleteWord(wordId: number) {
      return request<{ status: string; deleted_id: number }>(`/api/admin/words/${wordId}`, {
        method: 'DELETE',
      });
    },
    searchWords(q: string, courseId?: number | null) {
      const params = new URLSearchParams({ q });
      if (courseId) params.set('course_id', String(courseId));
      return request<{ words: AdminWordSearchItem[] }>(`/api/admin/words/search?${params.toString()}`);
    },
    sentences: {
      list(courseId: number, q?: string, limit = 100, offset = 0) {
        const params = new URLSearchParams({
          limit: String(limit),
          offset: String(offset),
        });
        if (q?.trim()) params.set('q', q.trim());
        return request<{ total_count?: number; sentences: AdminSentenceItem[] }>(
          `/api/admin/courses/${courseId}/sentences?${params.toString()}`,
        );
      },
      create(
        courseId: number,
        payload: {
          english: string;
          turkish: string;
          unit_id?: number | null;
          key_word?: string | null;
          required_words?: string | null;
          image_url?: string | null;
        },
      ) {
        return request<{ status: string; sentence: AdminSentenceItem }>(
          `/api/admin/courses/${courseId}/sentences`,
          { method: 'POST', body: payload },
        );
      },
      bulkCreate(courseId: number, linesText: string, unitId?: number | null) {
        return request<{
          status: string;
          created_count: number;
          skipped_count: number;
          skipped_lines: string[];
          sentences: AdminSentenceItem[];
        }>(`/api/admin/courses/${courseId}/sentences/bulk`, {
          method: 'POST',
          body: { lines_text: linesText, unit_id: unitId ?? null },
        });
      },
      update(
        sentenceId: number,
        payload: Partial<{
          english: string;
          turkish: string;
          unit_id: number | null;
          key_word: string | null;
          required_words: string | null;
          image_url: string | null;
        }>,
      ) {
        return request<{ status: string; sentence: AdminSentenceItem }>(
          `/api/admin/sentences/${sentenceId}`,
          { method: 'PUT', body: payload },
        );
      },
      remove(sentenceId: number) {
        return request<{ status: string; deleted_id: number }>(
          `/api/admin/sentences/${sentenceId}`,
          { method: 'DELETE' },
        );
      },
    },
    sendMessage(payload: {
      recipient_id?: number | null;
      role_filter?: 'all' | 'student' | 'teacher' | 'admin';
      subject: string;
      body: string;
      message_type?: string;
    }) {
      return request<{ status: string; sent_count: number }>('/api/admin/messages/send', {
        method: 'POST',
        body: payload,
      });
    },
    backups: {
      list() {
        return request<{ backups: AdminBackupItem[] }>('/api/admin/backup/list');
      },
      create() {
        return request<{ status: string; backup: AdminBackupItem }>('/api/admin/backup/create', {
          method: 'POST',
        });
      },
      preview(backupId: number) {
        return request<AdminBackupPreview>(`/api/admin/backup/${backupId}/preview`);
      },
      restore(backupId: number) {
        return request<{ status: string; summary: Record<string, number> }>(
          `/api/admin/backup/${backupId}/restore`,
          { method: 'POST' },
        );
      },
      restoreUpload(backupData: Record<string, unknown>) {
        return request<{ status: string; summary: Record<string, number> }>(
          '/api/admin/backup/restore-upload',
          { method: 'POST', body: { backup_data: backupData, mode: 'merge' } },
        );
      },
      remove(backupId: number) {
        return request<{ status: string; deleted_id: number }>(`/api/admin/backup/${backupId}`, {
          method: 'DELETE',
        });
      },
      async downloadById(backupId: number, filename: string) {
        const token = getStoredToken();
        const res = await fetch(`/api/admin/backup/${backupId}/download`, {
          headers: token ? { Authorization: `Bearer ${token}` } : {},
        });
        if (!res.ok) throw new ApiError('Yedek indirilemedi.', res.status);
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
      },
    },
    logs(limit = 50) {
      return request<{ logs: AdminLogItem[] }>(`/api/admin/logs?limit=${limit}`);
    },
    db: {
      tables() {
        return request<{ tables: AdminDbTableSummary[] }>('/api/admin/db/tables');
      },
      tableRows(tableName: string, limit = 50) {
        return request<AdminDbTableRowsResponse>(
          `/api/admin/db/tables/${encodeURIComponent(tableName)}?limit=${limit}`,
        );
      },
    },
    async downloadBackup() {
      const token = getStoredToken();
      const res = await fetch('/api/admin/backup/download', {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok) {
        throw new ApiError('Yedek indirilemedi.', res.status);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `englishbus_v3_backup_${new Date().toISOString().slice(0, 10)}.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    },
  },
};
