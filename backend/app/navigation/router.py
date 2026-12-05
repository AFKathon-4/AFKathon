import json
from pathlib import Path as FilePath

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.navigation.engine import NavigationError, compute_path, recalculate as recalc
from app.navigation.models import ExampleSession, NavigationPath, NavPathRequest, NavRecalculateRequest, RerouteResult

router = APIRouter()
EXAMPLE = FilePath(__file__).parent / 'fixtures' / 'backprop_demo.json'

ERROR_RESPONSES = {code: {'description': '{"error": {"code", "message", "details"}}'} for code in (409, 422)}


def _error(exc: NavigationError) -> JSONResponse:
    return JSONResponse(status_code=exc.status, content={'error': {'code': exc.code, 'message': exc.message, 'details': exc.details}})


@router.post('/path/generate', response_model=NavigationPath, responses=ERROR_RESPONSES)
def generate(body: NavPathRequest):
    try:
        return compute_path(body.graph, body.state, body.completed_concepts)
    except NavigationError as exc:
        return _error(exc)


@router.post('/path/recalculate', response_model=RerouteResult, responses=ERROR_RESPONSES)
def recalculate(body: NavRecalculateRequest):
    try:
        return recalc(body.graph, body.state, body.previous_path, body.reason, body.completed_concepts)
    except NavigationError as exc:
        return _error(exc)


@router.get('/path/example', response_model=ExampleSession)
def example():
    """'예시 학습자'용 역전파 그래프와 초기 지식 상태. 경로는 /path/generate가 실제로 계산한다."""
    return json.loads(EXAMPLE.read_text(encoding='utf-8'))
