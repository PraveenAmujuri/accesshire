import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { interviewApi } from '../api/interviewApi';
import { useAccessibility } from '../context/AccessibilityContext';
import {
  Briefcase,
  PlusCircle,
  Sparkles,
  Archive,
  ArrowRight,
  Loader2,
  AlertCircle,
} from 'lucide-react';

export default function JobProfilesPage() {
  const { highContrast } = useAccessibility();
  const [profiles, setProfiles] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [includeArchived, setIncludeArchived] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Create form state
  const [showCreate, setShowCreate] = useState(false);
  const [jobTitle, setJobTitle] = useState('');
  const [jobDomain, setJobDomain] = useState('Software Engineering');
  const [jobDescription, setJobDescription] = useState('');
  const [skillsInput, setSkillsInput] = useState('');
  const [experienceLevel, setExperienceLevel] = useState('fresher');
  const [preferredDifficulty, setPreferredDifficulty] = useState('medium');
  const [parsing, setParsing] = useState(false);
  const [saving, setSaving] = useState(false);

  const loadData = async () => {
    setLoading(true);
    setError('');
    try {
      const [profs, recs] = await Promise.all([
        interviewApi.listJobProfiles(includeArchived),
        interviewApi.getJobRecommendations(),
      ]);
      setProfiles(Array.isArray(profs) ? profs : []);
      setRecommendations(Array.isArray(recs) ? recs : []);
    } catch (err) {
      setError(err.message || 'Failed to load job profiles.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [includeArchived]);

  const handleParseDescription = async () => {
    if (!jobDescription.trim() || jobDescription.trim().length < 10) {
      setError('Please enter at least 10 characters in the job description to parse.');
      return;
    }
    setParsing(true);
    setError('');
    try {
      const parsed = await interviewApi.parseJobDescription({
        title: jobTitle,
        description: jobDescription,
      });
      if (parsed.job_title && !jobTitle.trim()) setJobTitle(parsed.job_title);
      if (parsed.domain) setJobDomain(parsed.domain);
      if (parsed.experience_level) setExperienceLevel(parsed.experience_level);
      if (Array.isArray(parsed.required_skills) && parsed.required_skills.length > 0) {
        setSkillsInput(parsed.required_skills.join(', '));
      }
    } catch (err) {
      setError(err.message || 'Failed to parse job description.');
    } finally {
      setParsing(false);
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    try {
      await interviewApi.createJobProfile({
        job_title: jobTitle,
        job_domain: jobDomain,
        job_description: jobDescription,
        required_skills: skillsInput.split(',').map((s) => s.trim()).filter(Boolean),
        experience_level: experienceLevel,
        preferred_difficulty: preferredDifficulty,
        source: 'custom',
      });
      setJobTitle('');
      setJobDescription('');
      setSkillsInput('');
      setShowCreate(false);
      await loadData();
    } catch (err) {
      setError(err.message || 'Failed to create job profile.');
    } finally {
      setSaving(false);
    }
  };

  const handleSaveRecommended = async (role) => {
    setError('');
    try {
      await interviewApi.createJobProfile({
        job_title: role.job_title,
        job_domain: role.job_domain,
        job_description: role.job_description,
        required_skills: role.required_skills,
        experience_level: role.recommended_experience_level || 'fresher',
        preferred_difficulty: 'medium',
        source: 'recommended',
      });
      await loadData();
    } catch (err) {
      setError(err.message || 'Failed to save recommended role.');
    }
  };

  const cardClass = highContrast
    ? 'bg-zinc-950 border-amber-400 text-amber-200'
    : 'bg-white border-slate-200 text-slate-900 shadow-sm';

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold flex items-center gap-2">
            <Briefcase className="w-7 h-7" />
            <span>Target Job Profiles</span>
          </h1>
          <p className="text-sm opacity-75 mt-1">
            Organize your preparation by target role or save recommended roles to practice.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowCreate((prev) => !prev)}
          className={`inline-flex items-center gap-2 px-4 py-2.5 rounded-xl font-semibold text-sm transition-colors ${
            highContrast
              ? 'bg-amber-400 text-black hover:bg-amber-300'
              : 'bg-indigo-600 text-white hover:bg-indigo-700'
          }`}
        >
          <PlusCircle className="w-4 h-4" />
          <span>{showCreate ? 'Close Form' : 'Create Job Profile'}</span>
        </button>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 text-sm flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {showCreate && (
        <form onSubmit={handleCreate} className={`p-6 rounded-2xl border space-y-4 ${cardClass}`}>
          <h2 className="text-lg font-bold">New Target Job Profile</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase mb-1" htmlFor="jp-title">Job Title</label>
              <input
                id="jp-title"
                required
                value={jobTitle}
                onChange={(e) => setJobTitle(e.target.value)}
                placeholder="e.g. AI Engineer"
                className="w-full px-3 py-2 border rounded-lg dark:bg-black dark:border-amber-400"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase mb-1" htmlFor="jp-domain">Domain</label>
              <input
                id="jp-domain"
                value={jobDomain}
                onChange={(e) => setJobDomain(e.target.value)}
                className="w-full px-3 py-2 border rounded-lg dark:bg-black dark:border-amber-400"
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="block text-xs font-semibold uppercase" htmlFor="jp-desc">Job Description</label>
              <button
                type="button"
                onClick={handleParseDescription}
                disabled={parsing}
                className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 dark:text-amber-400 hover:underline"
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>{parsing ? 'Parsing...' : 'Auto-Extract Skills with AI'}</span>
              </button>
            </div>
            <textarea
              id="jp-desc"
              rows={3}
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
              placeholder="Paste a job description to extract required skills automatically..."
              className="w-full px-3 py-2 border rounded-lg dark:bg-black dark:border-amber-400"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase mb-1" htmlFor="jp-skills">Required Skills (comma-separated)</label>
              <input
                id="jp-skills"
                value={skillsInput}
                onChange={(e) => setSkillsInput(e.target.value)}
                placeholder="Python, FastAPI, RAG"
                className="w-full px-3 py-2 border rounded-lg dark:bg-black dark:border-amber-400"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase mb-1" htmlFor="jp-exp">Experience Level</label>
              <select
                id="jp-exp"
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
              <label className="block text-xs font-semibold uppercase mb-1" htmlFor="jp-diff">Preferred Difficulty</label>
              <select
                id="jp-diff"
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

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={saving}
              className={`px-5 py-2 rounded-xl font-semibold text-sm ${
                highContrast ? 'bg-amber-400 text-black' : 'bg-indigo-600 text-white hover:bg-indigo-700'
              }`}
            >
              {saving ? 'Saving...' : 'Save Job Profile'}
            </button>
          </div>
        </form>
      )}

      {/* Saved Job Profiles */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-bold">Saved Job Profiles</h2>
          <label className="inline-flex items-center gap-2 text-xs font-medium cursor-pointer">
            <input
              type="checkbox"
              checked={includeArchived}
              onChange={(e) => setIncludeArchived(e.target.checked)}
            />
            <Archive className="w-3.5 h-3.5" />
            <span>Show Archived</span>
          </label>
        </div>

        {loading ? (
          <div className="py-10 text-center">
            <Loader2 className="w-6 h-6 animate-spin mx-auto" />
          </div>
        ) : profiles.length === 0 ? (
          <div className={`p-8 rounded-2xl border text-center text-sm opacity-75 ${cardClass}`}>
            No saved job profiles yet. Create one above or save a recommended practice role below.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {profiles.map((p) => (
              <Link
                key={p.profile_id}
                to={`/jobs/${p.profile_id}`}
                className={`p-5 rounded-2xl border transition-all hover:shadow-md flex flex-col justify-between gap-3 ${cardClass}`}
              >
                <div className="space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="font-bold text-lg">{p.job_title}</h3>
                    <span className="text-xs px-2 py-0.5 rounded-full border capitalize">
                      {p.is_archived ? 'Archived' : p.experience_level}
                    </span>
                  </div>
                  <p className="text-xs opacity-75">{p.job_domain}</p>
                  {p.required_skills?.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {p.required_skills.slice(0, 6).map((s) => (
                        <span key={s} className="text-xs px-2 py-0.5 rounded bg-slate-100 dark:bg-zinc-800">
                          {s}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
                <div className="flex items-center justify-between text-xs font-semibold pt-2 border-t border-slate-100 dark:border-zinc-800">
                  <span>Difficulty: {p.preferred_difficulty}</span>
                  <span className="inline-flex items-center gap-1">
                    Manage <ArrowRight className="w-3.5 h-3.5" />
                  </span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>

      {/* Recommended Roles to Practice */}
      <section className="space-y-4">
        <div>
          <h2 className="text-xl font-bold">Recommended Roles to Practice</h2>
          <p className="text-xs opacity-70">
            Curated practice role templates (not live job vacancies). Save any role to start tracking your preparation.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {recommendations.map((role) => (
            <div key={role.role_id} className={`p-5 rounded-2xl border flex flex-col justify-between gap-4 ${cardClass}`}>
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-bold">{role.job_title}</h3>
                  <span className="text-xs px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 dark:bg-amber-400/20 dark:text-amber-300">
                    Practice Role
                  </span>
                </div>
                <p className="text-xs opacity-75">{role.job_description}</p>
                <div className="flex flex-wrap gap-1">
                  {role.required_skills.slice(0, 5).map((s) => (
                    <span key={s} className="text-xs px-2 py-0.5 rounded bg-slate-100 dark:bg-zinc-800">
                      {s}
                    </span>
                  ))}
                </div>
              </div>
              <button
                type="button"
                onClick={() => handleSaveRecommended(role)}
                className={`w-full py-2 rounded-xl text-xs font-semibold border transition-colors ${
                  highContrast
                    ? 'border-amber-400 text-amber-300 hover:bg-amber-400 hover:text-black'
                    : 'border-indigo-600 text-indigo-600 hover:bg-indigo-50'
                }`}
              >
                Save as Target Profile
              </button>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
