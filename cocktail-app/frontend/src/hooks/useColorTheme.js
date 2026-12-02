import { useEffect, useLayoutEffect, useState } from 'react';

const storageKey = 'grillo-theme';
const darkMediaQuery = '(prefers-color-scheme: dark)';

function readPreference() {
  try {
    const saved = localStorage.getItem(storageKey);
    return saved === 'dark' || saved === 'light' ? saved : null;
  } catch {
    return null;
  }
}

export default function useColorTheme() {
  const [preference, setPreference] = useState(readPreference);
  const [systemDark, setSystemDark] = useState(() => window.matchMedia?.(darkMediaQuery)?.matches ?? false);
  const darkMode = preference ? preference === 'dark' : systemDark;

  useEffect(() => {
    if (preference) return undefined;
    const media = window.matchMedia?.(darkMediaQuery);
    if (!media) return undefined;
    const sync = () => setSystemDark(media.matches);
    media.addEventListener?.('change', sync);
    sync();
    return () => media.removeEventListener?.('change', sync);
  }, [preference]);

  useLayoutEffect(() => {
    document.documentElement.dataset.theme = darkMode ? 'dark' : 'light';
  }, [darkMode]);

  function toggleTheme() {
    const next = darkMode ? 'light' : 'dark';
    setPreference(next);
    try { localStorage.setItem(storageKey, next); } catch { /* Keep the theme for this visit. */ }
  }

  return [darkMode, toggleTheme];
}
