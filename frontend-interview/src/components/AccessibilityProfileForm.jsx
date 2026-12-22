import React from 'react';
import {
  DISABILITY_CATEGORIES,
  ACCOMMODATION_OPTIONS,
  getRecommendedAccommodations,
} from '../utils/accessibilityOptions';
import { Sparkles, Check } from 'lucide-react';

export default function AccessibilityProfileForm({ value, onChange, highContrast = false }) {
  const selectedCategories = value.disabilityCategories || [];

  const toggleCategory = (catId) => {
    const next = selectedCategories.includes(catId)
      ? selectedCategories.filter((id) => id !== catId)
      : [...selectedCategories, catId];
    onChange({ ...value, disabilityCategories: next });
  };

  const applyRecommended = () => {
    const rec = getRecommendedAccommodations(selectedCategories);
    onChange({ ...value, ...rec });
  };

  const toggleAccommodation = (key) => {
    onChange({ ...value, [key]: !value[key] });
  };

  const cardBase = highContrast
    ? 'border-amber-400/50 bg-zinc-900 text-amber-200'
    : 'border-slate-200 bg-slate-50 text-slate-800';

  const cardSelected = highContrast
    ? 'border-amber-400 bg-amber-400/20 text-amber-200 ring-1 ring-amber-400'
    : 'border-indigo-600 bg-indigo-50 text-indigo-950 ring-1 ring-indigo-600';

  return (
    <div className="space-y-6">
      {/* Optional Category Selection */}
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold">Accessibility Categories (Optional)</h3>
            <p className={`text-xs ${highContrast ? 'text-amber-300/80' : 'text-slate-500'}`}>
              Select any that apply, or leave unselected. Categories are private and never restrict job recommendations.
            </p>
          </div>
          {selectedCategories.length > 0 && (
            <button
              type="button"
              onClick={applyRecommended}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg border transition-colors ${
                highContrast
                  ? 'border-amber-400 bg-amber-400 text-black hover:bg-amber-300'
                  : 'border-indigo-600 bg-indigo-600 text-white hover:bg-indigo-700'
              }`}
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>Apply Recommended Defaults</span>
            </button>
          )}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {DISABILITY_CATEGORIES.map((cat) => {
            const isSelected = selectedCategories.includes(cat.id);
            return (
              <button
                key={cat.id}
                type="button"
                onClick={() => toggleCategory(cat.id)}
                aria-pressed={isSelected}
                className={`text-left p-3 rounded-xl border transition-all ${isSelected ? cardSelected : cardBase}`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-sm">{cat.label}</span>
                  {isSelected && <Check className="w-4 h-4 shrink-0" />}
                </div>
                <p className={`mt-1 text-xs ${highContrast ? 'text-amber-200/80' : 'text-slate-600'}`}>
                  {cat.description}
                </p>
              </button>
            );
          })}
        </div>
      </div>

      {/* Individual Accommodation Toggles */}
      <div className="space-y-3">
        <div>
          <h3 className="text-sm font-semibold">Accommodation Preferences</h3>
          <p className={`text-xs ${highContrast ? 'text-amber-300/80' : 'text-slate-500'}`}>
            Customize any setting below. You remain in full control of your preferences.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
          {ACCOMMODATION_OPTIONS.map((opt) => {
            const checked = Boolean(value[opt.key]);
            return (
              <label
                key={opt.key}
                className={`flex items-start gap-3 p-3 rounded-xl border cursor-pointer transition-colors ${
                  checked ? cardSelected : cardBase
                }`}
              >
                <input
                  type="checkbox"
                  checked={checked}
                  onChange={() => toggleAccommodation(opt.key)}
                  className="mt-0.5 h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                />
                <div className="text-xs">
                  <div className="font-semibold text-sm">{opt.label}</div>
                  <div className={highContrast ? 'text-amber-200/80' : 'text-slate-600'}>{opt.description}</div>
                </div>
              </label>
            );
          })}
        </div>

        {/* Font Size & Speech Rate */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider mb-1" htmlFor="a11y-font-size">
              Font Size
            </label>
            <select
              id="a11y-font-size"
              value={value.fontSize || 'text-base'}
              onChange={(e) => onChange({ ...value, fontSize: e.target.value })}
              className={`w-full px-3 py-2 border rounded-lg text-sm ${
                highContrast ? 'bg-black border-amber-400 text-amber-300' : 'bg-white border-slate-300 text-slate-900'
              }`}
            >
              <option value="text-sm">Small</option>
              <option value="text-base">Medium (Default)</option>
              <option value="text-lg">Large</option>
              <option value="text-xl">Extra Large</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider mb-1" htmlFor="a11y-speech-rate">
              Speech Rate ({Number(value.speechRate || 1.0).toFixed(1)}x)
            </label>
            <input
              id="a11y-speech-rate"
              type="range"
              min="0.5"
              max="2.0"
              step="0.1"
              value={value.speechRate || 1.0}
              onChange={(e) => onChange({ ...value, speechRate: parseFloat(e.target.value) })}
              className="w-full accent-indigo-600"
            />
          </div>
        </div>
      </div>
    </div>
  );
}
