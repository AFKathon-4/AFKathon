"""Shared server-only structured AI boundary. Mock requires an explicit fixture."""
import os
from typing import TypeVar
from pydantic import BaseModel

T = TypeVar('T', bound=BaseModel)

class AIError(RuntimeError):
    pass

def provider() -> str:
    value = os.getenv('AI_PROVIDER', 'mock').strip().lower()
    if value not in {'mock', 'gemini', 'vertex'}:
        raise AIError('Invalid AI_PROVIDER')
    return value

def generate_json(prompt: str, schema: type[T], *, mock: dict | None = None) -> T:
    mode = provider()
    if mode == 'mock':
        if mock is None:
            raise AIError('Explicit mock fixture required')
        return schema.model_validate(mock)
    model = os.getenv('GEMINI_MODEL', '').strip()
    if not model:
        raise AIError('GEMINI_MODEL is required')
    try:
        from google import genai
        from google.genai import types
        # 지식 지도 생성처럼 출력이 긴 호출이 있어 기본 60초. AI_TIMEOUT_MS로 조정한다.
        http = types.HttpOptions(timeout=int(os.getenv('AI_TIMEOUT_MS', '60000')))
        if mode == 'gemini':
            key = os.getenv('GEMINI_API_KEY', '').strip()
            if not key:
                raise AIError('GEMINI_API_KEY is required')
            client = genai.Client(api_key=key, http_options=http)
        else:
            project = os.getenv('GOOGLE_CLOUD_PROJECT', '').strip()
            location = os.getenv('GOOGLE_CLOUD_LOCATION', '').strip()
            if not project or not location:
                raise AIError('Vertex project and location are required')
            client = genai.Client(vertexai=True, project=project, location=location, http_options=http)
        response = client.models.generate_content(model=model, contents=prompt, config=types.GenerateContentConfig(response_mime_type='application/json', response_schema=schema))
        return schema.model_validate_json(response.text or '')
    except AIError:
        raise
    except Exception:
        raise AIError('AI request or response validation failed') from None
