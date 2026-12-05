import pytest
from pydantic import BaseModel, ValidationError
from app.shared.ai.client import generate_json, AIError

class Result(BaseModel):
    name: str

def test_mock(monkeypatch):
    monkeypatch.setenv('AI_PROVIDER', 'mock')
    assert generate_json('test', Result, mock={'name':'example'}).name == 'example'
    with pytest.raises(ValidationError):
        generate_json('test', Result, mock={})
    with pytest.raises(AIError):
        generate_json('test', Result)

def test_invalid_provider(monkeypatch):
    monkeypatch.setenv('AI_PROVIDER', 'invalid')
    with pytest.raises(AIError):
        generate_json('test', Result)
