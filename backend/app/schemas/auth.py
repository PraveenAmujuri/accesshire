from typing import List, Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field, field_validator

VALID_DISABILITY_CATEGORIES = (
    "autism",
    "intellectual_disability",
    "deaf_hard_of_hearing",
    "speech_disability",
)

VALID_FONT_SIZES = ("small", "medium", "large", "xlarge")

CATEGORY_RECOMMENDED_ACCOMMODATIONS: Dict[str, Dict[str, Any]] = {
    "autism": {
        "step_by_step_questions": True,
        "predictable_structure": True,
        "reduced_visual_distractions": True,
        "extended_response_time": True,
        "written_question_display": True,
    },
    "intellectual_disability": {
        "simplified_language": True,
        "step_by_step_questions": True,
        "extended_response_time": True,
        "repeat_question": True,
        "written_question_display": True,
    },
    "deaf_hard_of_hearing": {
        "written_question_display": True,
        "live_captions": True,
        "text_input": True,
    },
    "speech_disability": {
        "text_input": True,
        "voice_input": False,
        "voice_mode_enabled": False,
        "extended_response_time": True,
    },
}


def compute_recommended_accommodations(categories: List[str]) -> Dict[str, Any]:
    """Return suggested accommodation defaults for the given categories without forcing them."""
    merged: Dict[str, Any] = {}
    for cat in categories:
        rec = CATEGORY_RECOMMENDED_ACCOMMODATIONS.get(cat, {})
        for key, val in rec.items():
            # For boolean flags, True wins if any selected category recommends it,
            # except voice_input/voice_mode_enabled where speech_disability explicitly recommends False.
            if key in ("voice_input", "voice_mode_enabled") and val is False:
                merged[key] = False
            elif key not in merged:
                merged[key] = val
            elif isinstance(val, bool) and val:
                merged[key] = True
    return merged


class AccessibilityPreferences(BaseModel):
    # Private optional categories (never passed to Gemini agents)
    disability_categories: List[str] = Field(default_factory=list)

    # Existing six-field preferences (preserved for backward compatibility)
    high_contrast: bool = False
    font_size: str = "medium"
    voice_mode_enabled: bool = False
    speech_rate: float = 1.0
    simplified_language: bool = False
    extended_response_time: bool = True

    # Phase 16 extended accommodation preferences
    step_by_step_questions: bool = False
    written_question_display: bool = True
    live_captions: bool = False
    voice_input: bool = False
    text_input: bool = True
    text_to_speech: bool = False
    repeat_question: bool = True
    untimed_interview: bool = False
    reduced_visual_distractions: bool = False
    predictable_structure: bool = False

    @field_validator("disability_categories")
    @classmethod
    def validate_disability_categories(cls, v: List[str]) -> List[str]:
        seen = set()
        cleaned: List[str] = []
        for item in v:
            if item not in VALID_DISABILITY_CATEGORIES:
                raise ValueError(
                    f"Invalid disability category '{item}'. "
                    f"Allowed values: {', '.join(VALID_DISABILITY_CATEGORIES)}"
                )
            if item not in seen:
                seen.add(item)
                cleaned.append(item)
        return cleaned

    @field_validator("font_size")
    @classmethod
    def validate_font_size(cls, v: str) -> str:
        if v not in VALID_FONT_SIZES:
            raise ValueError(f"Invalid font_size '{v}'. Allowed values: {', '.join(VALID_FONT_SIZES)}")
        return v

    @field_validator("speech_rate")
    @classmethod
    def validate_speech_rate(cls, v: float) -> float:
        if v < 0.5 or v > 2.0:
            raise ValueError("speech_rate must be between 0.5 and 2.0")
        return v

class UserRegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    accessibility_preferences: Optional[AccessibilityPreferences] = None

class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    name: str
    email: str

class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    accessibility_preferences: AccessibilityPreferences
