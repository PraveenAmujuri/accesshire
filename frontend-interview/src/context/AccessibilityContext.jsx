import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { interviewApi } from '../api/interviewApi';

const AccessibilityContext = createContext();

const STORAGE_KEY = 'accesshire_a11y_prefs';

const FONT_CLASS_MAP = {
  small: 'text-sm',
  medium: 'text-base',
  large: 'text-lg',
  xlarge: 'text-xl',
  'text-sm': 'text-sm',
  'text-base': 'text-base',
  'text-lg': 'text-lg',
  'text-xl': 'text-xl',
};

const BACKEND_FONT_MAP = {
  'text-sm': 'small',
  'text-base': 'medium',
  'text-lg': 'large',
  'text-xl': 'xlarge',
  small: 'small',
  medium: 'medium',
  large: 'large',
  xlarge: 'xlarge',
};

export const DEFAULT_PREFERENCES = {
  highContrast: false,
  fontSize: 'text-base',
  simplifiedLanguage: false,
  voiceModeEnabled: false,
  speechRate: 1.0,
  extendedResponseTime: true,
};

function loadStoredPreferences() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_PREFERENCES;
    const parsed = JSON.parse(raw);
    return {
      ...DEFAULT_PREFERENCES,
      ...parsed,
      fontSize: FONT_CLASS_MAP[parsed.fontSize] || 'text-base',
    };
  } catch {
    return DEFAULT_PREFERENCES;
  }
}

export function AccessibilityProvider({ children }) {
  const [prefs, setPrefs] = useState(loadStoredPreferences);

  const persistLocal = useCallback((nextPrefs) => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(nextPrefs));
    } catch {
      // Ignore storage quota errors
    }
  }, []);

  const syncToBackend = useCallback(async (nextPrefs) => {
    const token = localStorage.getItem('accesshire_token');
    if (!token) return;
    try {
      await interviewApi.updatePreferences({
        high_contrast: Boolean(nextPrefs.highContrast),
        font_size: BACKEND_FONT_MAP[nextPrefs.fontSize] || 'medium',
        voice_mode_enabled: Boolean(nextPrefs.voiceModeEnabled),
        speech_rate: Number(nextPrefs.speechRate) || 1.0,
        simplified_language: Boolean(nextPrefs.simplifiedLanguage),
        extended_response_time: Boolean(nextPrefs.extendedResponseTime),
      });
    } catch {
      // Keep local preferences even if backend sync fails offline
    }
  }, []);

  const restoreFromBackend = useCallback(async () => {
    const token = localStorage.getItem('accesshire_token');
    if (!token) return;
    try {
      const profile = await interviewApi.getProfile();
      const ap = profile?.accessibility_preferences;
      if (!ap) return;
      const restored = {
        highContrast: Boolean(ap.high_contrast),
        fontSize: FONT_CLASS_MAP[ap.font_size] || 'text-base',
        simplifiedLanguage: Boolean(ap.simplified_language),
        voiceModeEnabled: Boolean(ap.voice_mode_enabled),
        speechRate: Number(ap.speech_rate) || 1.0,
        extendedResponseTime: ap.extended_response_time !== false,
      };
      setPrefs(restored);
      persistLocal(restored);
    } catch {
      // Ignore if unauthenticated or offline
    }
  }, [persistLocal]);

  useEffect(() => {
    restoreFromBackend();
  }, [restoreFromBackend]);

  const updatePreferences = useCallback(
    (patch) => {
      setPrefs((prev) => {
        const next = {
          ...prev,
          ...patch,
          fontSize: FONT_CLASS_MAP[patch.fontSize ?? prev.fontSize] || prev.fontSize,
        };
        persistLocal(next);
        syncToBackend(next);
        return next;
      });
    },
    [persistLocal, syncToBackend]
  );

  const toggleHighContrast = () => updatePreferences({ highContrast: !prefs.highContrast });
  const setFontSize = (size) => updatePreferences({ fontSize: size });

  return (
    <AccessibilityContext.Provider
      value={{
        ...prefs,
        toggleHighContrast,
        setFontSize,
        updatePreferences,
        restoreFromBackend,
      }}
    >
      <div
        className={`${
          prefs.highContrast ? 'dark bg-black text-amber-300 contrast-mode' : 'bg-slate-50 text-slate-900'
        } ${prefs.fontSize} min-h-screen transition-colors duration-200`}
      >
        {children}
      </div>
    </AccessibilityContext.Provider>
  );
}

export const useAccessibility = () => useContext(AccessibilityContext);
