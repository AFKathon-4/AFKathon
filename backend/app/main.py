import os
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from app.knowledge.router import router as knowledge
from app.diagnosis.router import router as diagnosis
from app.navigation.router import router as navigation
from app.learning.router import router as learning

app = FastAPI(title='Knowledge GPS Bootstrap',version='0.1.0')

@app.get('/health')
def health():
    return {'status':'ok','mode':'mock'}

@app.exception_handler(HTTPException)
def error(request, exc):
    return JSONResponse(status_code=exc.status_code,content={'error':{'code':str(exc.status_code),'message':str(exc.detail)}})

@app.exception_handler(RequestValidationError)
def validation(request, exc):
    return JSONResponse(status_code=422,content={'error':{'code':'validation','message':'Invalid request'}})

for router in [knowledge,diagnosis,navigation,learning]:
    app.include_router(router,prefix='/api/v1')

if os.getenv('API_MODE','mock') != 'mock':
    raise RuntimeError('Live mode is not implemented in bootstrap')
