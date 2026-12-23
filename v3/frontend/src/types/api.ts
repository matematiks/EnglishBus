export interface UserMe {
  id: number;
  username: string;
  role: 'student' | 'teacher' | 'admin';
  approval_status: string;
  teacher_code: string | null;
  assigned_teacher_id: number | null;
  active_course_id: number | null;
}

export interface AuthResponse {
  status: string;
  access_token: string;
  token_type: string;
  user: UserMe;
}

export interface RegisterResponse {
  status: string;
  message: string;
  requires_approval: boolean;
  assigned_teacher?: boolean;
  user: UserMe;
}

export interface CourseSummary {
  id: number;
  name: string;
  slug: string;
  level: string;
  description: string | null;
  order_number: number;
  lock_units: boolean;
  unit_count: number;
  total_words: number;
  is_locked?: boolean;
  lock_reason?: string | null;
  permanent_count?: number;
  permanent_percentage?: number;
  is_completed?: boolean;
}

export interface UnitProgress {
  total: number;
  seen: number;
  mastered: number;
  permanent: number;
  seen_percentage: number;
  mastered_percentage: number;
  permanent_percentage: number;
}

export interface UnitStatusItem {
  unit_id: number;
  name: string;
  stop_label: string;
  order_number: number;
  status: 'OPEN' | 'LOCKED';
  is_locked: boolean;
  lock_reason?: string | null;
  progress: UnitProgress;
}

export interface CourseUnitsResponse {
  course_id: number;
  current_step: number;
  daily_new_count: number;
  units: UnitStatusItem[];
}

export interface CourseStatsResponse {
  course_id: number;
  current_step: number;
  max_open_unit_order?: number;
  total_words: number;
  total_seen: number;
  progress_percentage: number;
  new_seen: number;
  mid_level: number;
  mastered: number;
  daily_new_count: number;
}

export type WordTierKey = 'new' | 'mid' | 'mastered';

export interface TierWordItem {
  word_id: number;
  english: string;
  turkish: string;
  order_number: number;
  unit_name: string;
  stop_label: string;
  repetition_count: number;
  next_review_step: number;
  audio_en_url: string | null;
  audio_tr_url: string | null;
}

export interface CourseTierWordsResponse {
  course_id: number;
  tier: WordTierKey;
  count: number;
  words: TierWordItem[];
}

export interface StudyCardItem {
  type: 'NEW' | 'REVIEW';
  word_id: number;
  english: string;
  turkish: string;
  image_url: string | null;
  audio_en_url: string | null;
  audio_tr_url: string | null;
  order_number: number;
  repetition_count: number;
  unit_id: number;
  logical_address?: string;
}

export interface StudyStartResponse {
  current_step: number;
  items: StudyCardItem[];
  total_count: number;
  total_available: number;
  has_more: boolean;
  active_unit_id: number | null;
  unit_progress: UnitProgress | null;
}

export interface StudyCompleteResponse {
  status: string;
  already_completed: boolean;
  new_step: number;
  words_updated: number;
  daily_new_count: number;
  unlocked_next_unit: boolean;
}

export interface SentenceCardItem {
  id: number;
  english: string;
  turkish: string;
  key_word: string | null;
  image_url: string | null;
  audio_en_url: string;
  audio_tr_url: string;
  is_sentence: boolean;
  seen_count?: number;
  card_type?: 'NEW' | 'REVIEW' | 'MASTERED';
}

export interface PracticeCompleteResponse {
  status: string;
  updated_count: number;
  sentence_step: number;
  mastered_count: number;
}

export interface PracticeSentencesResponse {
  status: string;
  message?: string | null;
  word_count_used: number;
  unlocked_sentence_count?: number;
  total_sentence_count?: number;
  seen_sentence_count?: number;
  mastered_sentence_count?: number;
  due_sentence_count?: number;
  sentences: SentenceCardItem[];
}

export interface SystemSettings {
  require_student_approval: boolean;
  maintenance_mode: boolean;
  maintenance_message: string;
}

export interface AdminStatsResponse {
  total_users: number;
  students_count: number;
  teachers_count: number;
  pending_approvals: number;
  total_courses: number;
  total_units: number;
  total_words: number;
  total_sentences?: number;
  total_messages: number;
  settings: SystemSettings;
}

export interface AdminUserItem {
  id: number;
  username: string;
  role: 'student' | 'teacher' | 'admin';
  approval_status: 'approved' | 'pending_approval' | 'rejected';
  teacher_code: string | null;
  assigned_teacher_id: number | null;
  active_course_id: number | null;
  created_at: string | null;
  last_login: string | null;
  approved_at: string | null;
  approved_by: number | null;
  words_learned: number;
  mastered_words: number;
}

export interface AdminCourseItem {
  id: number;
  name: string;
  slug: string;
  level: string;
  description: string;
  order_number: number;
  lock_units: boolean;
  is_published: boolean;
  unit_count?: number;
  word_count?: number;
}

export interface AdminUnitItem {
  id: number;
  course_id: number;
  name: string;
  stop_label: string;
  order_number: number;
  word_count?: number;
}

export interface AdminWordItem {
  id: number;
  course_id: number;
  unit_id: number;
  english: string;
  turkish: string;
  image_url: string | null;
  audio_en_url: string | null;
  audio_tr_url: string | null;
  order_number: number;
}

export interface TeacherStudentItem {
  id: number;
  username: string;
  approval_status: string;
  active_course_id: number | null;
  last_login: string | null;
  created_at: string | null;
  words_learned: number;
  mastered_words: number;
  current_step: number;
  days_inactive: number;
  activity_status: 'active' | 'inactive' | 'risk';
}

export interface TeacherStudentsResponse {
  teacher_code: string | null;
  summary: {
    total: number;
    active: number;
    inactive: number;
    risk: number;
  };
  students: TeacherStudentItem[];
}

export interface TeacherWeeklyTrendResponse {
  labels: string[];
  data: number[];
}

export interface TeacherLeaderboardItem {
  rank: number;
  id: number;
  username: string;
  words_learned: number;
  mastered_words: number;
}

export interface TeacherNoteItem {
  id: number;
  teacher_id: number;
  student_id: number;
  note: string;
  created_at: string | null;
}

export interface StudentGoalItem {
  id: number;
  teacher_id: number;
  student_id: number;
  title: string;
  target_words: number;
  deadline: string | null;
  is_completed: boolean;
  created_at: string | null;
}

export interface TeacherStudentDetailResponse {
  student: {
    id: number;
    username: string;
    last_login: string | null;
    days_inactive: number;
    activity_status: 'active' | 'inactive' | 'risk';
    current_step: number;
    words_learned: number;
    repetition_breakdown: {
      new_seen: number;
      mid_level: number;
      mastered: number;
    };
  };
  recent_words: Array<{
    word_id: number;
    english: string;
    turkish: string;
    repetition_count: number;
    next_review_step: number;
    last_updated: string | null;
  }>;
  notes: TeacherNoteItem[];
  goals: StudentGoalItem[];
}

export interface InboxMessageItem {
  id: number;
  sender_id: number | null;
  sender_username: string;
  subject: string;
  body: string;
  message_type: string;
  sent_at: string | null;
  read_at: string | null;
  is_read: boolean;
}

export interface InboxResponse {
  unread_count: number;
  messages: InboxMessageItem[];
}

export interface UserSettings {
  theme: 'paper' | 'night';
  accent_id: 'routemaster' | 'park' | 'navy';
  auto_play: boolean;
  show_images: boolean;
  audio_speed: number;
  sentence_audio_speed: number;
  daily_goal: number;
  avatar: string;
  active_course_id: number | null;
}

export interface AdminWordSearchItem extends AdminWordItem {
  course_name: string;
  unit_name: string;
}

export interface AdminBackupItem {
  id: number;
  filename: string;
  file_size_bytes: number;
  user_count: number;
  created_at: string | null;
  restored_at: string | null;
  exists: boolean;
}

export interface AdminBackupPreview {
  id: number;
  filename: string;
  exported_at: string | null;
  users_count: number;
  courses_count: number;
  units_count: number;
  words_count: number;
  sentences_count?: number;
  progress_count: number;
  sample_users: string[];
}

export interface AdminLogItem {
  id: number;
  admin_id: number | null;
  admin_username: string;
  action: string;
  target_name: string;
  details: string;
  created_at: string | null;
}

export interface AdminDbTableSummary {
  name: string;
  row_count: number;
}

export interface AdminDbTableRowsResponse {
  table: string;
  columns: string[];
  rows: Array<Record<string, unknown>>;
}

export interface AdminSentenceItem {
  id: number;
  course_id: number;
  unit_id: number | null;
  english: string;
  turkish: string;
  key_word: string | null;
  required_words: string;
  image_url: string | null;
  audio_en_url: string | null;
  audio_tr_url: string | null;
  order_number: number;
}
