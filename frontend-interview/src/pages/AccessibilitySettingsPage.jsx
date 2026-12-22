import React, { useState, useEffect } from 'react';
import { useAccessibility } from '../context/AccessibilityContext';
import AccessibilityProfileForm from '../components/AccessibilityProfileForm';
import { Save, CheckCircle2, Sliders } from 'lucide-react';

export default function AccessibilitySettingsPage() {
  const ctx = useAccessibility();
  const [draft, setDraft] = useState(ctx);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    setDraft({
      disabilityCategories: ctx.disabilityCategories || [],
      highContrast: ctx.highContrast,
      fontSize: ctx.fontSize,
      simplifiedLanguage: ctx.simplifiedLanguage,
      voiceModeEnabled: ctx.voiceModeEnabled,
      speechRate: ctx.speechRate,
      extendedResponseTime: ctx.extendedResponseTime,
      stepByStepQuestions: ctx.stepByStepQuestions,
      writtenQuestionDisplay: ctx.writtenQuestionDisplay,
      liveCaptions: ctx.liveCaptions,
      voiceInput: ctx.voiceInput,
      textInput: ctx.textInput,
      textToSpeech: ctx.textToSpeech,
      repeatQuestion: ctx.repeatQuestion,
      untimedInterview: ctx.untimedInterview,
      reducedVisualDistractions: ctx.reducedVisualDistractions,
      predictableStructure: ctx.predictableStructure,
    });
  }, [
    ctx.disabilityCategories,
    ctx.highContrast,
    ctx.fontSize,
    ctx.simplifiedLanguage,
    ctx.voiceModeEnabled,
    ctx.speechRate,
    ctx.extendedResponseTime,
    ctx.stepByStepQuestions,
    ctx.writtenQuestionDisplay,
    ctx.liveCaptions,
    ctx.voiceInput,
    ctx.textInput,
    ctx.textToSpeech,
    ctx.repeatQuestion,
    ctx.untimedInterview,
    ctx.reducedVisualDistractions,
    ctx.predictableStructure,
  ]);

  const handleSave = (e) => {
    e.preventDefault();
    ctx.updatePreferences(draft);
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-10 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Sliders className="w-6 h-6" />
            <span>Accessibility Profile & Preferences</span>
          </h1>
          <p className={`text-sm mt-1 ${ctx.highContrast ? 'text-amber-300/80' : 'text-slate-600'}`}>
            Manage your optional categories and individual interview accommodations anytime.
          </p>
        </div>
      </div>

      <form
        onSubmit={handleSave}
        className={`p-6 rounded-2xl border space-y-6 ${
          ctx.highContrast ? 'bg-zinc-950 border-amber-400' : 'bg-white border-slate-200 shadow-sm'
        }`}
      >
        <AccessibilityProfileForm value={draft} onChange={setDraft} highContrast={ctx.highContrast} />

        <div className="flex items-center justify-between pt-4 border-t border-slate-200 dark:border-amber-400/30">
          {saved ? (
            <span className="inline-flex items-center gap-1.5 text-sm font-medium text-emerald-600 dark:text-emerald-400">
              <CheckCircle2 className="w-4 h-4" />
              Preferences saved
            </span>
          ) : (
            <span />
          )}

          <button
            type="submit"
            className={`inline-flex items-center gap-2 px-5 py-2.5 rounded-xl font-semibold text-sm transition-colors ${
              ctx.highContrast
                ? 'bg-amber-400 text-black hover:bg-amber-300'
                : 'bg-indigo-600 text-white hover:bg-indigo-700'
            }`}
          >
            <Save className="w-4 h-4" />
            <span>Save Preferences</span>
          </button>
        </div>
      </form>
    </div>
  );
}
