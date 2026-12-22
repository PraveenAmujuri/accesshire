export const DISABILITY_CATEGORIES = [
  {
    id: 'autism',
    label: 'Autism',
    description: 'Prefer structured, predictable interview flow, clear topic transitions, and reduced visual distractions.',
    recommended: {
      stepByStepQuestions: true,
      predictableStructure: true,
      reducedVisualDistractions: true,
      extendedResponseTime: true,
      writtenQuestionDisplay: true,
    },
  },
  {
    id: 'intellectual_disability',
    label: 'Intellectual Disability',
    description: 'Prefer plain-language questions, one instruction at a time, and extra processing time.',
    recommended: {
      simplifiedLanguage: true,
      stepByStepQuestions: true,
      extendedResponseTime: true,
      repeatQuestion: true,
      writtenQuestionDisplay: true,
    },
  },
  {
    id: 'deaf_hard_of_hearing',
    label: 'Deaf / Hard of Hearing',
    description: 'Prefer visible written questions, live captions for spoken content, and flexible text or voice input.',
    recommended: {
      writtenQuestionDisplay: true,
      liveCaptions: true,
      textInput: true,
    },
  },
  {
    id: 'speech_disability',
    label: 'Speech Disability',
    description: 'Prefer text-based responses without compulsory microphone use and extra response time.',
    recommended: {
      textInput: true,
      voiceInput: false,
      voiceModeEnabled: false,
      extendedResponseTime: true,
    },
  },
];

export const ACCOMMODATION_OPTIONS = [
  { key: 'simplifiedLanguage', label: 'Simplified Language', description: 'Use plain, direct wording in questions.' },
  { key: 'stepByStepQuestions', label: 'Step-by-Step Questions', description: 'Break complex questions into smaller, sequential parts.' },
  { key: 'writtenQuestionDisplay', label: 'Written Question Display', description: 'Always show the current question as readable text.' },
  { key: 'liveCaptions', label: 'Live Captions', description: 'Display synchronized captions for spoken questions.' },
  { key: 'voiceInput', label: 'Voice Input', description: 'Allow answering questions using your microphone.' },
  { key: 'textInput', label: 'Text Input', description: 'Allow typing answers in a text box.' },
  { key: 'textToSpeech', label: 'Text-to-Speech', description: 'Read interview questions aloud.' },
  { key: 'repeatQuestion', label: 'Repeat Question', description: 'Show a control to repeat or clarify the current question.' },
  { key: 'extendedResponseTime', label: 'Extended Response Time', description: 'Allow extra time before prompting or advancing.' },
  { key: 'untimedInterview', label: 'Untimed Interview', description: 'Remove response countdowns and time pressure.' },
  { key: 'highContrast', label: 'High Contrast', description: 'Use high-contrast black and amber/white colors.' },
  { key: 'reducedVisualDistractions', label: 'Reduced Visual Distractions', description: 'Minimize decorative animations and visual clutter.' },
  { key: 'predictableStructure', label: 'Predictable Structure', description: 'Provide clear topic outlines and transition cues.' },
];

export function getRecommendedAccommodations(selectedCategories = []) {
  const merged = {};
  for (const catId of selectedCategories) {
    const cat = DISABILITY_CATEGORIES.find((c) => c.id === catId);
    if (!cat) continue;
    for (const [k, v] of Object.entries(cat.recommended)) {
      if ((k === 'voiceInput' || k === 'voiceModeEnabled') && v === false) {
        merged[k] = false;
      } else if (!(k in merged) || v === true) {
        merged[k] = v;
      }
    }
  }
  return merged;
}
