from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import categories, classify, config, data, ontologies, usage, compass, rag
from app.database import init_db

app = FastAPI(title="Ontology Service", version="1.0.0")

# 데이터베이스 초기화
@app.on_event("startup")
async def startup_event():
    init_db()

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # Vue 개발 서버
        "http://localhost:3001",  # Docker 프론트엔드
        "http://frontend:80",      # Docker 내부 네트워크
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API 라우터 등록
app.include_router(ontologies.router, prefix="/api/ontologies", tags=["ontologies"])
app.include_router(categories.router, prefix="/api/categories", tags=["categories"])
app.include_router(classify.router, prefix="/api/classify", tags=["classify"])
app.include_router(config.router, prefix="/api/config", tags=["config"])
app.include_router(data.router, prefix="/api/data", tags=["data"])
app.include_router(usage.router, prefix="/api/usage", tags=["usage"])
app.include_router(compass.router, prefix="/api/compass", tags=["compass"])
app.include_router(rag.router, prefix="/api/rag", tags=["rag"])

@app.get("/")
async def root():
    return {"message": "Ontology Service API"}

@app.get("/health")
async def health():
    return {"status": "healthy"}
