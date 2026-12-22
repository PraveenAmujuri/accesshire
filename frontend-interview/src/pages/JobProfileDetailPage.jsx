import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { interviewApi } from '../api/interviewApi';
import { useAccessibility } from '../context/AccessibilityContext';
import {
  ArrowLeft,
  Save,
  Archive,
  Trash2,
  Play,
  Loader2,
  AlertCircle,
} from 'lucide-react';

export default function JobProfileDetailPage() {
  const { profileId } = useParams();
  const navigate = useNavigate();
  const { highContrast } = useAccessibility();

  const [profile, setProfile] = useState(null);
  const [progress, setProgress] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  // Edit fields
  const [jobTitle, setJobTitle] = useState('');
  const [jobDomain, setJobDomain] = useState('');
  const [jobDescription, setJobDescription] = useState('');
  const [skillsInput, setSkillsInput] = useState('');
  const [experienceLevel, setExperienceLevel] = useState('fresher');
  const [preferredDifficulty, setPreferredDifficulty] = useState('medium');

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const [data, prog] = await Promise.all([
          interviewApi.getJobProfile(profileId),
          interviewApi.getJobProfileProgress(profileId).catch(() => null),
        ]);
        setProfile(data);
        setProgress(prog);
        setJobTitle(data.job_title);
        setJobDomain(data.job_domain);
        setJobDescription(data.job_description);
        setSkillsInput((data.required_skills || []).join(', '));
        setExperienceLevel(data.experience_level);
        setPreferredDifficulty(data.preferred_difficulty);
      } catch (err) {
        setError(err.message || 'Failed to load job profile.');
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [profileId]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    try {
      const updated = await interviewApi.updateJobProfile(profileId, {
        job_title: jobTitle,
        job_domain: jobDomain,
        job_description: jobDescription,
        required_skills: skillsInput.split(',').map((s) => s.trim()).filter(Boolean),
        experience_level: experienceLevel,
        preferred_difficulty: preferredDifficulty,
      });
      setProfile(updated);
    } catch (err) {
      setError(err.message || 'Failed to update job profile.');
    } finally {
      setSaving(false);
    }
  };

  const handleArchiveToggle = async () => {
    if (!profile) return;
    try {
      const updated = await interviewApi.archiveJobProfile(profileId, !profile.is_archived);
      setProfile(updated);
    } catch (err) {
      setError(err.message || 'Failed to update archive status.');
    }
  };

  const handleDelete = async () => {
    if (!window.confirm('Delete this job profile? Your past interview sessions will be preserved.')) {
      return;
    }
    try {
      await interviewApi.deleteJobProfile(profileId);
      navigate('/jobs');
    } catch (err) {
      setError(err.message || 'Failed to delete job profile.');
    }
  };

  if (loading) {
    return (
      <div className="py-16 text-center">
        <Loader2 className="w-6 h-6 animate-spin mx-auto" />
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto px-4 py-10 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <Link to="/jobs" className="inline-flex items-center gap-1.5 text-sm font-semibold hover:underline">
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Job Profiles</span>
        </Link>

        <div className="flex items-center gap-2">
          <Link
            to={`/setup?profileId=${profileId}`}
            className={`inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-sm font-semibold ${
              highContrast ? 'bg-amber-400 text-black' : 'bg-indigo-600 text-white hover:bg-indigo-700'
            }`}
          >
            <Play className="w-4 h-4" />
            <span>Start Practice Interview</span>
          </Link>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {profile && (
        <form
          onSubmit={handleSave}
          className={`p-6 rounded-2xl border space-y-4 ${
            highContrast ? 'bg-zinc-950 border-amber-400' : 'bg-white border-slate-200 shadow-sm'
          }`}
        >
          <div className="flex items-center justify-between">
            <h1 className="text-2xl font-bold">{profile.job_title}</h1>
            {profile.is_archived && (
              <span className="text-xs px-2.5 py-1 rounded-full border">Archived</span>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase mb-1">Job Title</label>
              <input
                value={jobTitle}
                onChange={(e) => setJobTitle(e.target.value)}
                required
                className="w-full px-3 py-2 border rounded-lg dark:bg-black dark:border-amber-400"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase mb-1">Domain</label>
              <input
                value={jobDomain}
                onChange={(e) => setJobDomain(e.target.value)}
                className="w-full px-3 py-2 border rounded-lg dark:bg-black dark:border-amber-400"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase mb-1">Job Description</label>
            <textarea
              rows={4}
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
              className="w-full px-3 py-2 border rounded-lg dark:bg-black dark:border-amber-400"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase mb-1">Required Skills</label>
              <input
                value={skillsInput}
                onChange={(e) => setSkillsInput(e.target.value)}
                className="w-full px-3 py-2 border rounded-lg dark:bg-black dark:border-amber-400"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase mb-1">Experience Level</label>
              <select
                value={experienceLevel}
                onChange={(e) => setExperienceLevel(e.target.value)}
                className="w-full px-3 py-2 border rounded-lg dark:bg-black dark:border-amber-400"
              >
                <option value="fresher">Fresher</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase mb-1">Preferred Difficulty</label>
              <select
                value={preferredDifficulty}
                onChange={(e) => setPreferredDifficulty(e.target.value)}
                className="w-full px-3 py-2 border rounded-lg dark:bg-black dark:border-amber-400"
              >
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-4 border-t border-slate-200 dark:border-amber-400/30">
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={handleArchiveToggle}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border text-xs font-semibold"
              >
                <Archive className="w-3.5 h-3.5" />
                <span>{profile.is_archived ? 'Restore Profile' : 'Archive Profile'}</span>
              </button>
              <button
                type="button"
                onClick={handleDelete}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-red-300 text-red-600 text-xs font-semibold hover:bg-red-50"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>Delete</span>
              </button>
            </div>

            <button
              type="submit"
              disabled={saving}
              className={`inline-flex items-center gap-1.5 px-5 py-2 rounded-xl text-sm font-semibold ${
                highContrast ? 'bg-amber-400 text-black' : 'bg-indigo-600 text-white hover:bg-indigo-700'
              }`}
            >
              <Save className="w-4 h-4" />
              <span>{saving ? 'Saving...' : 'Save Changes'}</span>
            </button>
          </div>
        </form>
      )}

      {progress && (
        <div
          className={`p-6 rounded-2xl border space-y-4 ${
            highContrast ? 'bg-zinc-950 border-amber-400' : 'bg-white border-slate-200 shadow-sm'
          }`}
        >
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold">Job-Specific Progress</h2>
            <span className="text-xs opacity-75">
              {progress.completed_sessions} completed / {progress.total_sessions} total sessions
            </span>
          </div>

          {progress.latest_comparison?.insufficient_evidence ? (
            <p className="text-sm opacity-75">{progress.latest_comparison.reason}</p>
          ) : (
            <div className="space-y-2 text-sm">
              <div className="flex flex-wrap gap-4 text-xs">
                <span>Latest Score: <strong>{progress.latest_comparison.latest_score}</strong></span>
                <span>Previous Score: <strong>{progress.latest_comparison.previous_score}</strong></span>
                <span>Delta: <strong>{progress.latest_comparison.score_delta >= 0 ? `+${progress.latest_comparison.score_delta}` : progress.latest_comparison.score_delta}</strong></span>
              </div>
              {progress.latest_comparison.fairness_note && (
                <p className="text-xs italic opacity-75">{progress.latest_comparison.fairness_note}</p>
              )}
            </div>
          )}

          {progress.timeline?.length > 0 && (
            <div className="space-y-1.5 pt-2 border-t border-slate-200 dark:border-amber-400/20">
              <div className="text-xs font-semibold uppercase opacity-70">Score Timeline</div>
              <div className="flex flex-wrap gap-2">
                {progress.timeline.map((item, idx) => (
                  <div key={item.session_id || idx} className="px-3 py-1.5 rounded-lg border text-xs">
                    Session {idx + 1}: <strong>{item.average_score}</strong> ({item.difficulty})
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
