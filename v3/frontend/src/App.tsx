import { useCallback, useEffect, useState } from 'react';
import { AdminPanelView } from './components/AdminPanelView';
import { LoginView } from './components/LoginView';
import { RouteMapView } from './components/RouteMapView';
import { ACCENT_OPTIONS } from './components/SettingsSheet';
import { StudyView } from './components/StudyView';
import { TeacherPanelView } from './components/TeacherPanelView';
import { api, getStoredToken, setStoredToken, setUnauthorizedHandler } from './lib/api';
import type { UserMe, UserSettings } from './types/api';

const THEME_KEY = 'englishbus_v3_theme';
const ACCENT_KEY = 'englishbus_v3_accent';

const DEFAULT_USER_SETTINGS: UserSettings = {
  theme: localStorage.getItem(THEME_KEY) === 'night' ? 'night' : 'paper',
  accent_id:
    (localStorage.getItem(ACCENT_KEY) as UserSettings['accent_id']) || 'routemaster',
  auto_play: true,
  show_images: true,
  audio_speed: 1.0,
  sentence_audio_speed: 1.0,
  daily_goal: 10,
  avatar: '🚌',
  active_course_id: null,
};

type Screen =
  | { name: 'map' }
  | { name: 'study'; courseId: number; unitId: number | null; mode: 'words' | 'sentences' }
  | { name: 'admin' }
  | { name: 'teacher' };

export function App() {
  const [user, setUser] = useState<UserMe | null>(null);
  const [bootstrapping, setBootstrapping] = useState(true);
  const [screen, setScreen] = useState<Screen>({ name: 'map' });
  const [userSettings, setUserSettings] = useState<UserSettings>(DEFAULT_USER_SETTINGS);

  useEffect(() => {
    document.documentElement.classList.toggle('theme-night', userSettings.theme === 'night');
    localStorage.setItem(THEME_KEY, userSettings.theme);
  }, [userSettings.theme]);

  useEffect(() => {
    const found =
      ACCENT_OPTIONS.find((a) => a.id === userSettings.accent_id) ?? ACCENT_OPTIONS[0];
    document.documentElement.style.setProperty('--accent', found.hex);
    document.documentElement.style.setProperty('--accent-hover', found.hoverHex);
    localStorage.setItem(ACCENT_KEY, found.id);
  }, [userSettings.accent_id]);

  const loadRemoteSettings = useCallback(() => {
    api.settings
      .get()
      .then((remote) => setUserSettings(remote))
      .catch(() => {});
  }, []);

  const handleUpdateSettings = useCallback((partial: Partial<UserSettings>) => {
    setUserSettings((prev) => ({ ...prev, ...partial }));
    api.settings
      .update(partial)
      .then((updated) => setUserSettings(updated))
      .catch(() => {});
  }, []);

  const handleLogout = useCallback(() => {
    setStoredToken(null);
    setUser(null);
    setScreen({ name: 'map' });
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(handleLogout);

    const token = getStoredToken();
    if (!token) {
      setBootstrapping(false);
      return;
    }

    api.auth
      .me()
      .then((me) => {
        setUser(me);
        loadRemoteSettings();
      })
      .catch(() => setStoredToken(null))
      .finally(() => setBootstrapping(false));
  }, [handleLogout, loadRemoteSettings]);

  if (bootstrapping) {
    return (
      <div className="min-h-screen flex items-center justify-center text-sm text-[var(--ink-muted)]">
        EnglishBus hazırlanıyor...
      </div>
    );
  }

  if (!user) {
    return (
      <LoginView
        onAuthenticated={(token, me) => {
          setStoredToken(token);
          setUser(me);
          setScreen({ name: 'map' });
          loadRemoteSettings();
        }}
      />
    );
  }

  if (screen.name === 'admin' && user.role === 'admin') {
    return <AdminPanelView currentUser={user} onBack={() => setScreen({ name: 'map' })} />;
  }

  if (screen.name === 'teacher' && (user.role === 'teacher' || user.role === 'admin')) {
    return <TeacherPanelView user={user} onBack={() => setScreen({ name: 'map' })} />;
  }

  if (screen.name === 'study') {
    return (
      <StudyView
        courseId={screen.courseId}
        unitId={screen.unitId}
        mode={screen.mode}
        userSettings={userSettings}
        onBack={() => setScreen({ name: 'map' })}
      />
    );
  }

  return (
    <RouteMapView
      user={user}
      userSettings={userSettings}
      onUpdateSettings={handleUpdateSettings}
      onStartStudy={(courseId, unitId, mode) =>
        setScreen({ name: 'study', courseId, unitId, mode })
      }
      onOpenAdmin={() => setScreen({ name: 'admin' })}
      onOpenTeacher={() => setScreen({ name: 'teacher' })}
      onLogout={handleLogout}
    />
  );
}

export default App;
