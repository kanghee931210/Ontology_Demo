"""
RAG (Retrieval-Augmented Generation) API
- 기본 RAG: 청크 기반 검색
- 온톨로지 RAG: 카테고리 관계 기반 확장 검색
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging
import time
import os
import asyncio

from app.database import (
    get_db, DocumentChunkDB, RAGConfigDB, RAGQueryLogDB,
    DatasetDB, CategoryDB, OntologyEdgeDB, SessionLocal
)
from app.services.llm_service import get_llm_service

logger = logging.getLogger(__name__)
router = APIRouter()

# ChromaDB 클라이언트 (싱글톤)
_chroma_client = None

def get_chroma_client():
    """ChromaDB 클라이언트 가져오기"""
    global _chroma_client
    if _chroma_client is None:
        try:
            import chromadb
            
            # 영속적 저장소 사용
            persist_dir = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
            os.makedirs(persist_dir, exist_ok=True)
            
            # ChromaDB 클라이언트 초기화 (최신 API 사용)
            try:
                # PersistentClient 사용 (최신 방식)
                _chroma_client = chromadb.PersistentClient(path=persist_dir)
                logger.info(f"ChromaDB PersistentClient 초기화 완료: {persist_dir}")
            except Exception as e1:
                logger.warning(f"PersistentClient 실패, 구버전 시도: {e1}")
                # 구버전 호환
                from chromadb.config import Settings
                _chroma_client = chromadb.Client(Settings(
                    chroma_db_impl="duckdb+parquet",
                    persist_directory=persist_dir,
                    anonymized_telemetry=False
                ))
                logger.info(f"ChromaDB Client 초기화 완료: {persist_dir}")
        except Exception as e:
            logger.error(f"ChromaDB 초기화 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            # 인메모리 모드로 폴백
            try:
                import chromadb
                _chroma_client = chromadb.Client()
                logger.warning("ChromaDB 인메모리 모드로 폴백")
            except Exception as e2:
                logger.error(f"인메모리 ChromaDB도 실패: {e2}")
                raise
    return _chroma_client


# 임베딩 모델 (싱글톤)
_embedding_model = None

def get_embedding_model():
    """임베딩 모델 가져오기 (싱글톤, 로컬 캐시 사용)"""
    global _embedding_model
    if _embedding_model is None:
        from sentence_transformers import SentenceTransformer
        
        # 로컬 모델 저장 경로 설정
        model_name = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
        
        # backend 디렉토리 내에 models 디렉토리 생성
        # __file__: backend/app/api/rag.py
        # backend 디렉토리로 이동: backend/app/api -> backend/app -> backend (2단계 위)
        current_file = os.path.abspath(__file__)  # backend/app/api/rag.py의 절대 경로
        backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(current_file)))  # backend 디렉토리
        default_model_dir = os.path.join(backend_dir, "models", "embedding_model")
        local_model_dir = os.getenv("EMBEDDING_MODEL_DIR", default_model_dir)
        os.makedirs(local_model_dir, exist_ok=True)
        
        # 모델 파일이 있는지 확인 (config.json 존재 여부로 판단)
        model_path = os.path.join(local_model_dir, "paraphrase-multilingual-MiniLM-L12-v2")
        config_path = os.path.join(model_path, "config.json")
        
        logger.info(f"모델 경로 확인: {model_path}")
        logger.info(f"config.json 존재 여부: {os.path.exists(config_path)}")
        
        if os.path.exists(config_path):
            # 로컬에 모델이 있으면 로컬 경로에서 로드
            logger.info(f"로컬 모델 로딩 중: {model_path}")
            try:
                _embedding_model = SentenceTransformer(model_path)
                logger.info("로컬 모델 로딩 완료")
            except Exception as e:
                logger.warning(f"로컬 모델 로딩 실패: {e}, 원격 모델 다운로드 시도")
                _embedding_model = SentenceTransformer(model_name)
                logger.info(f"모델을 로컬에 저장 중: {model_path}")
                _embedding_model.save(model_path)
                logger.info("모델 저장 완료")
        else:
            # 로컬에 모델이 없으면 다운로드하고 로컬에 저장
            logger.info(f"모델 다운로드 중: {model_name} (처음 한 번만 다운로드됩니다)")
            _embedding_model = SentenceTransformer(model_name)
            
            # 모델을 로컬에 저장
            logger.info(f"모델을 로컬에 저장 중: {model_path}")
            try:
                _embedding_model.save(model_path)
                logger.info(f"모델 저장 완료: {model_path}")
                logger.info("다음부터는 로컬 모델을 사용합니다.")
            except Exception as e:
                logger.error(f"모델 저장 실패: {e}")
                logger.warning("모델 저장에 실패했지만 계속 진행합니다. 다음 실행 시 다시 다운로드됩니다.")
    
    return _embedding_model


# ============== Pydantic Models ==============

class RAGConfigCreate(BaseModel):
    dataset_id: int
    name: str
    chunk_size: int = 500
    chunk_overlap: int = 50
    ontology_id: Optional[int] = None


class RAGConfigResponse(BaseModel):
    id: int
    dataset_id: int
    name: str
    chunk_size: int
    chunk_overlap: int
    total_chunks: int
    ontology_id: Optional[int]
    classified_chunks: int
    vector_store_id: Optional[str]
    status: str
    ai_review: Optional[Dict]
    created_at: datetime


class VectorizeRequest(BaseModel):
    rag_config_id: int


class RAGQueryRequest(BaseModel):
    rag_config_id: int
    query: str
    mode: str = "basic"  # basic, ontology
    top_k: int = 5


class RAGQueryResponse(BaseModel):
    query: str
    mode: str
    answer: str
    retrieved_chunks: List[Dict]
    related_categories: Optional[List[Dict]] = None
    latency_ms: int


class AIKeyReviewRequest(BaseModel):
    rag_config_id: int


class EnhanceChunksRequest(BaseModel):
    rag_config_id: int
    mode: str  # summarize, expand, examples, qa, keywords
    scope: str  # all, unclassified, classified, category
    category_id: Optional[int] = None
    batch_size: int = 10


# ============== RAG Config APIs ==============

@router.post("/configs", response_model=RAGConfigResponse)
async def create_rag_config(
    config: RAGConfigCreate,
    db: Session = Depends(get_db)
):
    """RAG 구성 생성"""
    # 데이터셋 확인
    dataset = db.query(DatasetDB).filter(DatasetDB.id == config.dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="데이터셋을 찾을 수 없습니다.")
    
    # 기존 청크 수 확인
    chunk_count = db.query(DocumentChunkDB).filter(
        DocumentChunkDB.dataset_id == config.dataset_id
    ).count()
    
    # 분류된 청크 수
    classified_count = db.query(DocumentChunkDB).filter(
        DocumentChunkDB.dataset_id == config.dataset_id,
        DocumentChunkDB.category_id != None
    ).count()
    
    db_config = RAGConfigDB(
        dataset_id=config.dataset_id,
        name=config.name,
        chunk_size=config.chunk_size,
        chunk_overlap=config.chunk_overlap,
        total_chunks=chunk_count,
        ontology_id=config.ontology_id,
        classified_chunks=classified_count,
        status="created" if chunk_count == 0 else "chunked"
    )
    
    db.add(db_config)
    db.commit()
    db.refresh(db_config)
    
    return RAGConfigResponse(
        id=db_config.id,
        dataset_id=db_config.dataset_id,
        name=db_config.name,
        chunk_size=db_config.chunk_size,
        chunk_overlap=db_config.chunk_overlap,
        total_chunks=db_config.total_chunks,
        ontology_id=db_config.ontology_id,
        classified_chunks=db_config.classified_chunks,
        vector_store_id=db_config.vector_store_id,
        status=db_config.status,
        ai_review=db_config.ai_review,
        created_at=db_config.created_at
    )


@router.get("/configs", response_model=List[RAGConfigResponse])
async def get_rag_configs(
    dataset_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """RAG 구성 목록 조회 (벡터 DB 자동 확인 및 동기화)"""
    # DB 쿼리를 비동기로 처리
    loop = asyncio.get_event_loop()
    
    def _get_configs():
        db_session = SessionLocal()
        try:
            query = db_session.query(RAGConfigDB)
            if dataset_id:
                query = query.filter(RAGConfigDB.dataset_id == dataset_id)
            return query.order_by(RAGConfigDB.created_at.desc()).all()
        finally:
            db_session.close()
    
    configs = await loop.run_in_executor(None, _get_configs)
    
    # 각 구성에 대해 벡터 DB 존재 여부 확인 및 자동 동기화 (비동기 처리)
    client = get_chroma_client()
    
    async def update_config_info(config):
        """개별 config 정보 업데이트 (비동기)"""
        def _update():
            db_session = SessionLocal()
            try:
                # 최신 청크 정보로 업데이트
                chunk_count = db_session.query(DocumentChunkDB).filter(
                    DocumentChunkDB.dataset_id == config.dataset_id
                ).count()
                classified_count = db_session.query(DocumentChunkDB).filter(
                    DocumentChunkDB.dataset_id == config.dataset_id,
                    DocumentChunkDB.category_id != None
                ).count()
                
                config.total_chunks = chunk_count
                config.classified_chunks = classified_count
                
                # 벡터 DB 자동 확인 및 동기화
                collection_name = f"rag_{config.id}_{config.dataset_id}"
                check_names = []
                if config.vector_store_id:
                    check_names.append(config.vector_store_id)
                check_names.append(collection_name)
                
                for check_name in check_names:
                    try:
                        if hasattr(client, 'get_collection'):
                            try:
                                collection = client.get_collection(name=check_name)
                                try:
                                    count = collection.count()
                                    if count > 0:
                                        if not config.vector_store_id:
                                            config.vector_store_id = check_name
                                            logger.info(f"벡터 DB 자동 할당: {check_name} ({count}개 문서)")
                                        if config.status != "ready":
                                            config.status = "ready"
                                            logger.info(f"벡터 DB 자동 동기화: {check_name} ({count}개 문서)")
                                        db_session.commit()
                                        break
                                except Exception:
                                    pass
                            except:
                                continue
                    except Exception:
                        continue
            finally:
                db_session.close()
        
        await loop.run_in_executor(None, _update)
    
    # 모든 config를 병렬로 처리
    await asyncio.gather(*[update_config_info(config) for config in configs])
    
    return [
        RAGConfigResponse(
            id=c.id,
            dataset_id=c.dataset_id,
            name=c.name,
            chunk_size=c.chunk_size,
            chunk_overlap=c.chunk_overlap,
            total_chunks=c.total_chunks,
            ontology_id=c.ontology_id,
            classified_chunks=c.classified_chunks,
            vector_store_id=c.vector_store_id,
            status=c.status,
            ai_review=c.ai_review,
            created_at=c.created_at
        )
        for c in configs
    ]


@router.get("/configs/{config_id}", response_model=RAGConfigResponse)
async def get_rag_config(config_id: int, db: Session = Depends(get_db)):
    """RAG 구성 상세 조회"""
    # DB 쿼리를 비동기로 처리
    loop = asyncio.get_event_loop()
    
    def _get_config():
        db_session = SessionLocal()
        try:
            return db_session.query(RAGConfigDB).filter(RAGConfigDB.id == config_id).first()
        finally:
            db_session.close()
    
    config = await loop.run_in_executor(None, _get_config)
    if not config:
        raise HTTPException(status_code=404, detail="RAG 구성을 찾을 수 없습니다.")
    
    # 최신 청크 정보로 업데이트 (비동기 처리)
    def _update_chunk_info():
        db_session = SessionLocal()
        try:
            chunk_count = db_session.query(DocumentChunkDB).filter(
                DocumentChunkDB.dataset_id == config.dataset_id
            ).count()
            classified_count = db_session.query(DocumentChunkDB).filter(
                DocumentChunkDB.dataset_id == config.dataset_id,
                DocumentChunkDB.category_id != None
            ).count()
            return chunk_count, classified_count
        finally:
            db_session.close()
    
    chunk_count, classified_count = await loop.run_in_executor(None, _update_chunk_info)
    config.total_chunks = chunk_count
    config.classified_chunks = classified_count
    
    # 벡터 DB 존재 여부 확인 및 상태 업데이트 (비동기 처리)
    if config.vector_store_id:
        def _check_vector_db():
            db_session = SessionLocal()
            try:
                db_config = db_session.query(RAGConfigDB).filter(RAGConfigDB.id == config_id).first()
                if not db_config:
                    return
                
                try:
                    client = get_chroma_client()
                    try:
                        if hasattr(client, 'get_collection'):
                            collection = client.get_collection(name=config.vector_store_id)
                            try:
                                count = collection.count()
                                if count > 0 and db_config.status != "ready":
                                    db_config.status = "ready"
                                    db_session.commit()
                                    logger.info(f"벡터 DB 자동 감지: {config.vector_store_id} ({count}개 문서)")
                                    config.status = "ready"  # 반환할 객체도 업데이트
                            except:
                                pass
                    except:
                        pass
                except Exception as e:
                    logger.debug(f"벡터 DB 확인 중 오류 (무시 가능): {e}")
            finally:
                db_session.close()
        
        await loop.run_in_executor(None, _check_vector_db)
    
    return RAGConfigResponse(
        id=config.id,
        dataset_id=config.dataset_id,
        name=config.name,
        chunk_size=config.chunk_size,
        chunk_overlap=config.chunk_overlap,
        total_chunks=config.total_chunks,
        ontology_id=config.ontology_id,
        classified_chunks=config.classified_chunks,
        vector_store_id=config.vector_store_id,
        status=config.status,
        ai_review=config.ai_review,
        created_at=config.created_at
    )


@router.put("/configs/{config_id}")
async def update_rag_config(
    config_id: int,
    ontology_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """RAG 구성 업데이트 (온톨로지 등)"""
    config = db.query(RAGConfigDB).filter(RAGConfigDB.id == config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="RAG 구성을 찾을 수 없습니다.")
    
    if ontology_id is not None:
        config.ontology_id = ontology_id if ontology_id > 0 else None
    
    db.commit()
    db.refresh(config)
    
    return RAGConfigResponse(
        id=config.id,
        dataset_id=config.dataset_id,
        name=config.name,
        chunk_size=config.chunk_size,
        chunk_overlap=config.chunk_overlap,
        total_chunks=config.total_chunks,
        ontology_id=config.ontology_id,
        classified_chunks=config.classified_chunks,
        vector_store_id=config.vector_store_id,
        status=config.status,
        ai_review=config.ai_review,
        created_at=config.created_at
    )


@router.delete("/configs/{config_id}")
async def delete_rag_config(config_id: int, db: Session = Depends(get_db)):
    """RAG 구성 삭제"""
    config = db.query(RAGConfigDB).filter(RAGConfigDB.id == config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="RAG 구성을 찾을 수 없습니다.")
    
    # ChromaDB 컬렉션 삭제
    if config.vector_store_id:
        try:
            client = get_chroma_client()
            if hasattr(client, 'delete_collection'):
                try:
                    client.delete_collection(name=config.vector_store_id)
                except:
                    client.delete_collection(config.vector_store_id)
        except Exception as e:
            logger.warning(f"ChromaDB 컬렉션 삭제 실패 (무시 가능): {e}")
    
    # 쿼리 로그 삭제
    db.query(RAGQueryLogDB).filter(RAGQueryLogDB.rag_config_id == config_id).delete()
    
    db.delete(config)
    db.commit()
    
    return {"message": "RAG 구성이 삭제되었습니다."}


# ============== Vector Store APIs ==============

# 벡터화 진행 상황 저장 (인메모리, 프로덕션에서는 Redis 등 사용 권장)
_vectorization_progress = {}

@router.post("/vectorize")
async def create_vector_store(
    request: VectorizeRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """청크를 벡터화하여 ChromaDB에 저장 (기존 컬렉션이 있으면 재사용, 백그라운드 처리)"""
    config = db.query(RAGConfigDB).filter(RAGConfigDB.id == request.rag_config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="RAG 구성을 찾을 수 없습니다.")
    
    # 청크 조회
    chunks = db.query(DocumentChunkDB).filter(
        DocumentChunkDB.dataset_id == config.dataset_id
    ).all()
    
    if not chunks:
        raise HTTPException(status_code=400, detail="벡터화할 청크가 없습니다.")
    
    # ChromaDB 컬렉션 확인
    client = get_chroma_client()
    collection_name = f"rag_{config.id}_{config.dataset_id}"
    
    # 기존 컬렉션이 있는지 확인
    collection_exists = False
    existing_count = 0
    
    try:
        if hasattr(client, 'get_collection'):
            try:
                existing_collection = client.get_collection(name=collection_name)
                collection_exists = True
                # 기존 컬렉션의 문서 수 확인
                try:
                    existing_count = existing_collection.count()
                    logger.info(f"기존 컬렉션 발견: {collection_name}, 문서 수: {existing_count}")
                except:
                    pass
            except:
                pass
    except Exception as e:
        logger.debug(f"컬렉션 확인 중 오류 (무시 가능): {e}")
    
    # 기존 컬렉션이 있고 문서가 있으면 재사용
    if collection_exists and existing_count > 0:
        logger.info(f"기존 벡터 DB 재사용: {collection_name} ({existing_count}개 문서)")
        config.vector_store_id = collection_name
        config.status = "ready"
        db.commit()
        
        return {
            "success": True,
            "collection_name": collection_name,
            "total_vectors": existing_count,
            "message": f"기존 벡터 DB를 재사용합니다. ({existing_count}개 문서)",
            "reused": True
        }
    
    # 새로 생성해야 하는 경우 - 백그라운드 작업으로 처리
    progress_key = f"vectorize_{config.id}"
    _vectorization_progress[progress_key] = {
        "status": "processing",
        "total": len(chunks),
        "processed": 0,
        "progress_percent": 0,
        "status_text": "벡터화 시작..."
    }
    
    # 상태를 "processing"으로 설정
    config.status = "processing"
    db.commit()
    
    # 백그라운드 작업으로 처리 시작
    background_tasks.add_task(
        _process_vectorization_background,
        progress_key, request.rag_config_id, config.dataset_id, collection_name, collection_exists
    )
    
    return {
        "success": True,
        "collection_name": collection_name,
        "message": f"{len(chunks)}개 청크 벡터화를 시작했습니다. 백그라운드에서 처리 중입니다.",
        "reused": False,
        "processing": True
    }


async def _process_vectorization_background(
    progress_key: str,
    config_id: int,
    dataset_id: int,
    collection_name: str,
    collection_exists: bool
):
    """백그라운드에서 벡터화 처리"""
    from app.database import SessionLocal
    
    db = SessionLocal()
    try:
        config = db.query(RAGConfigDB).filter(RAGConfigDB.id == config_id).first()
        if not config:
            logger.error(f"RAG 구성 {config_id}를 찾을 수 없습니다.")
            return
        
        # 청크 조회
        chunks = db.query(DocumentChunkDB).filter(
            DocumentChunkDB.dataset_id == dataset_id
        ).all()
        
        if not chunks:
            _vectorization_progress[progress_key].update({
                "status": "failed",
                "status_text": "벡터화할 청크가 없습니다."
            })
            config.status = "failed"
            db.commit()
            return
        
        # ChromaDB 클라이언트
        client = get_chroma_client()
        
        # 기존 컬렉션 삭제 (있으면, 비어있을 수 있음)
        if collection_exists:
            try:
                if hasattr(client, 'delete_collection'):
                    client.delete_collection(name=collection_name)
                else:
                    client.delete_collection(collection_name)
                logger.info(f"기존 빈 컬렉션 삭제: {collection_name}")
            except Exception as e:
                logger.warning(f"기존 컬렉션 삭제 실패 (무시 가능): {e}")
        
        # 컬렉션 생성 (최신 API 지원)
        try:
            # PersistentClient (최신 API)
            if hasattr(client, 'get_or_create_collection'):
                collection = client.get_or_create_collection(
                    name=collection_name,
                    metadata={"hnsw:space": "cosine"}
                )
            elif hasattr(client, 'create_collection'):
                collection = client.create_collection(
                    name=collection_name,
                    metadata={"hnsw:space": "cosine"}
                )
            else:
                raise Exception("ChromaDB 클라이언트 API를 인식할 수 없습니다")
        except Exception as e:
            logger.error(f"컬렉션 생성 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            _vectorization_progress[progress_key].update({
                "status": "failed",
                "status_text": f"컬렉션 생성 실패: {str(e)}"
            })
            config.status = "failed"
            db.commit()
            return
        
        # 임베딩 모델 로드 (싱글톤 사용)
        model = get_embedding_model()
        
        # 청크 임베딩 및 저장 (비동기로 처리)
        batch_size = 100
        total_added = 0
        total_chunks = len(chunks)
        
        for i in range(0, total_chunks, batch_size):
            batch = chunks[i:i + batch_size]
            
            texts = [c.content for c in batch]
            
            # 임베딩 생성은 별도 스레드에서 실행 (비동기 처리)
            loop = asyncio.get_event_loop()
            embeddings = await loop.run_in_executor(
                None,
                lambda: model.encode(texts).tolist()
            )
            
            ids = [str(c.id) for c in batch]
            metadatas = [
                {
                    "chunk_id": c.id,
                    "dataset_id": c.dataset_id,
                    "category_id": c.category_id or -1,
                    "category_name": c.category_name or "",
                    "source": c.chunk_metadata.get("source_filename", "") if c.chunk_metadata else ""
                }
                for c in batch
            ]
            
            # ChromaDB 저장도 별도 스레드에서 실행
            await loop.run_in_executor(
                None,
                lambda: collection.add(
                    ids=ids,
                    embeddings=embeddings,
                    documents=texts,
                    metadatas=metadatas
                )
            )
            
            total_added += len(batch)
            processed = min(i + batch_size, total_chunks)
            progress_percent = int((processed / total_chunks) * 100)
            
            _vectorization_progress[progress_key].update({
                "processed": processed,
                "progress_percent": progress_percent,
                "status_text": f"벡터화 진행 중... {processed}/{total_chunks}"
            })
            
            logger.info(f"벡터화 진행: {processed}/{total_chunks}")
        
        # 설정 업데이트
        config.vector_store_id = collection_name
        config.status = "ready"
        db.commit()
        
        _vectorization_progress[progress_key].update({
            "status": "completed",
            "processed": total_added,
            "progress_percent": 100,
            "status_text": f"완료! {total_added}개 청크가 벡터화되었습니다."
        })
        
        logger.info(f"벡터화 완료: {total_added}개 청크")
        
    except Exception as e:
        logger.error(f"벡터화 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        _vectorization_progress[progress_key].update({
            "status": "failed",
            "status_text": f"오류 발생: {str(e)}"
        })
        if config:
            config.status = "failed"
            db.commit()
    finally:
        db.close()


@router.get("/vectorize/{config_id}/progress")
async def get_vectorization_progress(config_id: int):
    """벡터화 진행 상황 조회"""
    progress_key = f"vectorize_{config_id}"
    return _vectorization_progress.get(progress_key, {
        "status": "not_found",
        "status_text": "진행 상황을 찾을 수 없습니다."
    })


# ============== RAG Query APIs ==============

@router.post("/query", response_model=RAGQueryResponse)
async def query_rag(
    request: RAGQueryRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """RAG 쿼리 실행"""
    start_time = time.time()
    
    # DB 쿼리를 비동기로 처리하여 세션 점유 시간 최소화
    loop = asyncio.get_event_loop()
    
    def _get_config():
        db_session = SessionLocal()
        try:
            return db_session.query(RAGConfigDB).filter(RAGConfigDB.id == request.rag_config_id).first()
        finally:
            db_session.close()
    
    config = await loop.run_in_executor(None, _get_config)
    if not config:
        raise HTTPException(status_code=404, detail="RAG 구성을 찾을 수 없습니다.")
    
    if not config.vector_store_id:
        raise HTTPException(status_code=400, detail="벡터 스토어가 생성되지 않았습니다. 먼저 벡터화를 실행해주세요.")
    
    # DB 세션을 빠르게 해제하기 위해 필요한 정보만 추출
    config_ontology_id = config.ontology_id
    config_vector_store_id = config.vector_store_id
    
    try:
        # 임베딩 모델 로드 (싱글톤 사용)
        model = get_embedding_model()
        
        # 쿼리 임베딩 (비동기 처리)
        query_embedding = await loop.run_in_executor(
            None,
            lambda: model.encode(request.query).tolist()
        )
        
        # ChromaDB에서 검색
        client = get_chroma_client()
        
        # 컬렉션 존재 여부 확인
        try:
            # PersistentClient (최신 API)
            if hasattr(client, 'get_collection'):
                try:
                    collection = client.get_collection(name=config_vector_store_id)
                except Exception:
                    # get_or_create_collection 시도
                    collection = client.get_or_create_collection(
                        name=config_vector_store_id,
                        metadata={"hnsw:space": "cosine"}
                    )
            # 구버전 Client
            elif hasattr(client, 'get_collection'):
                collection = client.get_collection(config_vector_store_id)
            else:
                raise Exception("ChromaDB 클라이언트 API를 인식할 수 없습니다")
        except Exception as e:
            logger.error(f"ChromaDB 컬렉션 조회 실패: {e}")
            import traceback
            logger.error(traceback.format_exc())
            
            # 컬렉션 목록 확인
            try:
                if hasattr(client, 'list_collections'):
                    collections = client.list_collections()
                    collection_names = [c.name for c in collections] if collections else []
                    logger.info(f"사용 가능한 컬렉션: {collection_names}")
            except Exception as e2:
                logger.warning(f"컬렉션 목록 조회 실패: {e2}")
            
            raise HTTPException(
                status_code=400, 
                detail=f"벡터 DB가 생성되지 않았습니다. 먼저 벡터 DB를 생성해주세요. (컬렉션: {config_vector_store_id})"
            )
        
        # 기본 검색 (비동기 처리)
        results = await loop.run_in_executor(
            None,
            lambda: collection.query(
                query_embeddings=[query_embedding],
                n_results=request.top_k,
                include=["documents", "metadatas", "distances"]
            )
        )
        
        retrieved_chunks = []
        if results['documents'] and len(results['documents']) > 0 and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                meta = results['metadatas'][0][i] if results['metadatas'] and len(results['metadatas']) > 0 else {}
                distance = results['distances'][0][i] if results['distances'] and len(results['distances']) > 0 else 1.0
                
                # category_id 처리 (JSON에서 숫자로 변환)
                category_id = meta.get("category_id")
                if category_id == -1:
                    category_id = None
                
                retrieved_chunks.append({
                    "content": doc,
                    "category_id": category_id,
                    "category_name": meta.get("category_name", ""),
                    "source": meta.get("source", ""),
                    "similarity": round(1 - distance, 4)  # 코사인 거리 -> 유사도
                })
        
        related_categories = None
        
        # 온톨로지 모드: 점점 파생되어가면서 관련 카테고리의 청크도 추가 검색
        if request.mode == "ontology" and config_ontology_id:
            logger.info(f"온톨로지 모드 활성화: ontology_id={config_ontology_id}")
            related_categories = []
            
            # 검색된 청크의 카테고리 수집 (1단계)
            found_category_ids = set()
            for chunk in retrieved_chunks:
                cat_id = chunk.get("category_id")
                if cat_id and cat_id != -1 and cat_id is not None:
                    found_category_ids.add(int(cat_id))
            
            logger.info(f"1단계 검색된 청크의 카테고리 ID: {found_category_ids}")
            
            # 재귀적으로 연결된 카테고리 찾기 (별도 세션 사용, 비동기 처리)
            async def find_connected_categories_async(category_ids, max_depth=2):
                """재귀적으로 연결된 카테고리를 찾기 (비동기)"""
                def _query_categories(cat_ids, depth=0, max_d=max_depth, visited=None):
                    """내부 동기 쿼리 함수"""
                    if visited is None:
                        visited = set()
                    
                    if depth > max_d:
                        return set(), []
                    
                    db_session = SessionLocal()
                    try:
                        connected_ids = set()
                        category_info_list = []
                        
                        for cat_id in cat_ids:
                            if cat_id in visited:
                                continue
                            visited.add(cat_id)
                            
                            # 인바운드 (원인 카테고리들)
                            inbound_edges = db_session.query(OntologyEdgeDB).filter(
                                OntologyEdgeDB.target_category_id == cat_id
                            ).all()
                            
                            # 아웃바운드 (결과 카테고리들)
                            outbound_edges = db_session.query(OntologyEdgeDB).filter(
                                OntologyEdgeDB.source_category_id == cat_id
                            ).all()
                            
                            all_edges = inbound_edges + outbound_edges
                            logger.info(f"{depth+1}단계: 카테고리 {cat_id}의 연결된 엣지 수: {len(all_edges)}")
                            
                            for edge in all_edges:
                                related_id = edge.target_category_id if edge.source_category_id == cat_id else edge.source_category_id
                                
                                if related_id not in found_category_ids and related_id not in connected_ids:
                                    connected_ids.add(related_id)
                                    
                                    # 관계 정보 저장
                                    cat = db_session.query(CategoryDB).filter(CategoryDB.id == related_id).first()
                                    if cat:
                                        category_info_list.append({
                                            "category_id": related_id,
                                            "category_name": cat.name,
                                            "relation_type": edge.relation_type,
                                            "from_category_id": cat_id,
                                            "depth": depth + 1
                                        })
                            
                            # 재귀적으로 다음 단계 찾기
                            if depth < max_d and connected_ids:
                                next_level_ids, next_level_info = _query_categories(
                                    list(connected_ids), depth + 1, max_d, visited
                                )
                                connected_ids.update(next_level_ids)
                                category_info_list.extend(next_level_info)
                        
                        return connected_ids, category_info_list
                    finally:
                        db_session.close()
                
                # 별도 스레드에서 실행
                return await loop.run_in_executor(None, _query_categories, list(category_ids))
            
            # 재귀적으로 연결된 카테고리 찾기 (최대 2단계까지)
            connected_category_ids, category_info_list = await find_connected_categories_async(found_category_ids, max_depth=2)
            related_categories = category_info_list
            
            logger.info(f"파생된 카테고리 ID (모든 단계): {connected_category_ids}")
            logger.info(f"관련 카테고리 정보: {len(related_categories)}개")
            
            # 연결된 카테고리의 청크 추가 검색
            if connected_category_ids:
                try:
                    # ChromaDB where 절 처리 (category_id가 -1이 아닌 것만)
                    category_list = [int(cat_id) for cat_id in connected_category_ids if cat_id != -1 and cat_id is not None]
                    logger.info(f"추가 검색할 카테고리 ID 리스트: {category_list}")
                    
                    if category_list:
                        # ChromaDB where 절 쿼리 (각 카테고리별로 검색, 비동기 처리)
                        additional_chunks = []
                        loop = asyncio.get_event_loop()
                        
                        async def query_category_chunks(cat_id):
                            """카테고리별 청크 검색 (비동기)"""
                            try:
                                def _query(cid):
                                    return collection.query(
                                        query_embeddings=[query_embedding],
                                        n_results=min(2, request.top_k),  # 카테고리당 최대 2개
                                        where={"category_id": cid},
                                        include=["documents", "metadatas", "distances"]
                                    )
                                
                                cat_results = await loop.run_in_executor(None, _query, cat_id)
                                return cat_id, cat_results
                            except Exception as e:
                                logger.warning(f"카테고리 {cat_id} 청크 검색 실패: {e}")
                                return cat_id, None
                        
                        # 병렬로 여러 카테고리 검색
                        tasks = [query_category_chunks(cat_id) for cat_id in category_list[:10]]
                        category_results = await asyncio.gather(*tasks)
                        
                        for cat_id, cat_results in category_results:
                            if cat_results is None:
                                continue
                            
                            if cat_results['documents'] and len(cat_results['documents']) > 0:
                                for i, doc in enumerate(cat_results['documents'][0]):
                                    meta = cat_results['metadatas'][0][i] if cat_results['metadatas'] and len(cat_results['metadatas']) > 0 else {}
                                    distance = cat_results['distances'][0][i] if cat_results['distances'] and len(cat_results['distances']) > 0 else 1.0
                                    
                                    # 중복 제거
                                    if not any(c["content"] == doc for c in retrieved_chunks):
                                        # depth 정보 찾기
                                        depth = 1
                                        for cat_info in category_info_list:
                                            if cat_info["category_id"] == cat_id:
                                                depth = cat_info.get("depth", 1)
                                                break
                                        
                                        additional_chunks.append({
                                            "content": doc,
                                            "category_id": cat_id,
                                            "category_name": meta.get("category_name", ""),
                                            "source": meta.get("source", ""),
                                            "similarity": round(1 - distance, 4),
                                            "from_related": True,  # 관련 카테고리에서 온 청크 표시
                                            "depth": depth  # 파생 단계
                                        })
                        
                        # 추가 청크를 유사도 순으로 정렬하여 추가
                        additional_chunks.sort(key=lambda x: (x.get("depth", 1), -x["similarity"]))
                        retrieved_chunks.extend(additional_chunks[:request.top_k * 2])  # 더 많은 청크 포함
                        logger.info(f"추가 검색된 청크 수: {len(additional_chunks)}")
                        
                    else:
                        logger.warning("추가 검색할 유효한 카테고리가 없습니다")
                except Exception as e:
                    logger.error(f"관련 카테고리 청크 검색 실패: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
            else:
                logger.info("연결된 카테고리가 없습니다")
        
        # LLM으로 답변 생성
        llm_service = get_llm_service()
        
        context = "\n\n---\n\n".join([
            f"[출처: {c.get('source', '알 수 없음')}]\n{c['content']}" 
            for c in retrieved_chunks[:10]  # 상위 10개만 사용
        ])
        
        if not context.strip():
            raise HTTPException(status_code=400, detail="검색된 청크가 없습니다. 벡터 DB를 먼저 생성해주세요.")
        
        # 프롬프트 구성 (검색된 문서는 additional_context로 전달하여 토큰 계산에 포함)
        if request.mode == "ontology" and related_categories:
            related_info = "\n".join([
                f"- {r['category_name']} ({r['relation_type']})"
                for r in related_categories
            ])
            user_prompt = f"""다음 문서들과 관련 카테고리 정보를 참고하여 질문에 답변해주세요.

## 관련 카테고리 (온톨로지 관계)
{related_info}

## 질문
{request.query}

## 답변 (관련 문서와 카테고리 관계를 고려하여 종합적으로 답변해주세요):"""
        else:
            user_prompt = f"""다음 문서들을 참고하여 질문에 답변해주세요.

## 질문
{request.query}

## 답변:"""
        
        # RAG 쿼리로 명시하고, 검색된 문서를 additional_context로 전달
        answer = await llm_service.generate_response(
            user_prompt, 
            operation="rag_query",
            additional_context=f"## 검색된 문서\n{context}"
        )
        
        latency = int((time.time() - start_time) * 1000)
        
        # 쿼리 로그 저장 (백그라운드 작업으로 처리, 응답은 즉시 반환)
        def _save_log():
            db_session = SessionLocal()
            try:
                log = RAGQueryLogDB(
                    rag_config_id=request.rag_config_id,
                    query=request.query,
                    mode=request.mode,
                    retrieved_chunks=[{"content": c["content"][:200], "similarity": c["similarity"]} for c in retrieved_chunks],
                    related_categories=related_categories,
                    response=answer,
                    latency_ms=latency
                )
                db_session.add(log)
                db_session.commit()
            except Exception as e:
                logger.error(f"로그 저장 실패: {e}")
                db_session.rollback()
            finally:
                db_session.close()
        
        # 백그라운드 작업으로 로그 저장 (응답은 즉시 반환)
        background_tasks.add_task(_save_log)
        
        return RAGQueryResponse(
            query=request.query,
            mode=request.mode,
            answer=answer,
            retrieved_chunks=retrieved_chunks,
            related_categories=related_categories,
            latency_ms=latency
        )
        
    except Exception as e:
        logger.error(f"RAG 쿼리 실패: {e}")
        raise HTTPException(status_code=500, detail=f"RAG 쿼리 실패: {str(e)}")


# ============== AI Key (가이드) API ==============

@router.post("/ai-review")
async def ai_key_review(
    request: AIKeyReviewRequest,
    db: Session = Depends(get_db)
):
    """AI 키: RAG 데이터 적합성 검토 및 가이드 제공"""
    config = db.query(RAGConfigDB).filter(RAGConfigDB.id == request.rag_config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="RAG 구성을 찾을 수 없습니다.")
    
    # 청크 샘플 조회
    chunks = db.query(DocumentChunkDB).filter(
        DocumentChunkDB.dataset_id == config.dataset_id
    ).limit(20).all()
    
    if not chunks:
        return {
            "score": 0,
            "status": "error",
            "message": "청크가 없습니다. 먼저 문서를 청크로 분할해주세요.",
            "recommendations": ["문서를 업로드하고 청크 분할을 실행하세요."]
        }
    
    # 통계 수집
    total_chunks = db.query(DocumentChunkDB).filter(
        DocumentChunkDB.dataset_id == config.dataset_id
    ).count()
    
    classified_chunks = db.query(DocumentChunkDB).filter(
        DocumentChunkDB.dataset_id == config.dataset_id,
        DocumentChunkDB.category_id != None
    ).count()
    
    avg_chunk_size = sum(len(c.content) for c in chunks) // len(chunks) if chunks else 0
    
    # 샘플 청크 내용
    sample_contents = [c.content[:300] for c in chunks[:5]]
    
    llm_service = get_llm_service()
    
    prompt = f"""RAG(Retrieval-Augmented Generation) 시스템 구축을 위한 데이터 품질을 평가해주세요.

## 데이터 통계
- 총 청크 수: {total_chunks}개
- 분류된 청크: {classified_chunks}개 ({round(classified_chunks/total_chunks*100, 1) if total_chunks > 0 else 0}%)
- 평균 청크 크기: {avg_chunk_size}자
- 청크 설정: {config.chunk_size}자 (오버랩 {config.chunk_overlap}자)
- 온톨로지 연결: {"예" if config.ontology_id else "아니오"}

## 샘플 청크 (처음 5개)
{chr(10).join([f"[청크 {i+1}]{chr(10)}{content}..." for i, content in enumerate(sample_contents)])}

## RAG 적합성 체크리스트 평가
다음 항목들을 체크하고 평가해주세요:

1. **데이터 품질**
   - [ ] 청크 내용이 명확하고 의미 있는가?
   - [ ] 불필요한 노이즈나 빈 청크가 없는가?
   - [ ] 문맥이 잘 보존되어 있는가?

2. **청크 크기 적절성**
   - [ ] 평균 청크 크기가 적절한가? (권장: 200-800자)
   - [ ] 너무 작거나 큰 청크가 많은가?
   - [ ] 오버랩이 적절한가? (권장: 10-20%)

3. **RAG 검색 적합성**
   - [ ] 각 청크가 독립적으로 검색 가능한가?
   - [ ] 청크 간 중복이 적절한가?
   - [ ] 검색 시 유용한 정보를 포함하는가?

4. **데이터 보강 필요성**
   - [ ] 예시 데이터가 충분한가?
   - [ ] 다양한 케이스를 다루고 있는가?
   - [ ] 추가 데이터가 필요한 영역이 있는가?

5. **온톨로지 활용**
   - [ ] 온톨로지 분류가 잘 되어 있는가?
   - [ ] 온톨로지 RAG 활용 가능성이 있는가?

## 응답 형식 (JSON)
{{
    "score": 75,
    "quality_grade": "B",
    "rag_suitability": "적합",
    "chunk_size_assessment": "적절함",
    "strengths": ["강점1", "강점2"],
    "weaknesses": ["약점1"],
    "recommendations": ["권장사항1", "권장사항2", "권장사항3"],
    "checklist": {{
        "data_quality": true,
        "chunk_size_appropriate": true,
        "search_suitable": true,
        "needs_data_augmentation": false,
        "ontology_ready": {"true" if config.ontology_id else "false"}
    }},
    "data_augmentation_suggestions": ["예시 추가 권장", "특정 영역 데이터 보강 필요"],
    "examples_needed": ["예시1", "예시2"],
    "ontology_recommendation": "온톨로지 RAG 활용 시 추가 이점",
    "summary": "전체 평가 요약 (2-3문장)"
}}
"""
    
    try:
        # AI Key 리뷰는 "rag_review" operation으로 로깅
        response = await llm_service.generate_response(prompt, operation="rag_review")
        
        import json
        import re
        
        # JSON 추출
        json_match = re.search(r'\{[\s\S]*\}', response)
        if json_match:
            review = json.loads(json_match.group())
        else:
            review = {
                "score": 70,
                "quality_grade": "B",
                "rag_suitability": "평가 실패",
                "recommendations": ["수동으로 데이터 품질을 검토해주세요."],
                "summary": response[:500]
            }
        
        # 설정에 저장 (참고용, 하지만 매번 새로 분석)
        config.ai_review = review
        db.commit()
        
        # 항상 새로운 분석 결과 반환 (플래시 방식)
        return review
        
    except Exception as e:
        logger.error(f"AI 리뷰 실패: {e}")
        return {
            "score": 0,
            "status": "error",
            "message": f"AI 리뷰 실패: {str(e)}",
            "recommendations": ["API 설정을 확인하고 다시 시도해주세요."]
        }


# ============== Query History ==============

@router.get("/configs/{config_id}/history")
async def get_query_history(
    config_id: int,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """RAG 쿼리 히스토리 조회"""
    logs = db.query(RAGQueryLogDB).filter(
        RAGQueryLogDB.rag_config_id == config_id
    ).order_by(RAGQueryLogDB.created_at.desc()).limit(limit).all()
    
    return [
        {
            "id": log.id,
            "query": log.query,
            "mode": log.mode,
            "response": log.response[:500] if log.response else None,
            "latency_ms": log.latency_ms,
            "created_at": log.created_at
        }
        for log in logs
    ]


# ============== RAG 콘텐츠 강화 API ==============

# 강화 진행 상황 저장 (인메모리, 프로덕션에서는 Redis 등 사용 권장)
_enhancement_progress = {}

@router.post("/enhance-chunks")
async def enhance_chunks(
    request: EnhanceChunksRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """청크 내용을 LLM으로 강화"""
    config = db.query(RAGConfigDB).filter(RAGConfigDB.id == request.rag_config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="RAG 구성을 찾을 수 없습니다.")
    
    # 청크 조회 (범위에 따라 필터링)
    query = db.query(DocumentChunkDB).filter(
        DocumentChunkDB.dataset_id == config.dataset_id
    )
    
    if request.scope == "unclassified":
        query = query.filter(DocumentChunkDB.category_id == None)
    elif request.scope == "classified":
        query = query.filter(DocumentChunkDB.category_id != None)
    elif request.scope == "category" and request.category_id:
        query = query.filter(DocumentChunkDB.category_id == request.category_id)
    
    chunks = query.all()
    
    if not chunks:
        raise HTTPException(status_code=400, detail="강화할 청크가 없습니다.")
    
    # 진행 상황 초기화
    progress_key = f"enhance_{config.id}"
    _enhancement_progress[progress_key] = {
        "status": "processing",
        "total": len(chunks),
        "processed": 0,
        "success": 0,
        "failed": 0,
        "progress_percent": 0,
        "status_text": "강화 시작..."
    }
    
    # 백그라운드 작업으로 처리 시작
    background_tasks.add_task(
        _process_enhancement_background,
        progress_key, config.dataset_id, request.scope, request.category_id,
        request.mode, request.batch_size
    )
    
    return {
        "message": f"{len(chunks)}개 청크 강화를 시작했습니다.",
        "total_chunks": len(chunks)
    }


async def _process_enhancement_background(
    progress_key: str,
    dataset_id: int,
    scope: str,
    category_id: Optional[int],
    mode: str,
    batch_size: int
):
    """청크 강화 처리 (백그라운드)"""
    from app.database import SessionLocal
    
    db = SessionLocal()
    llm_service = get_llm_service()
    
    try:
        # 청크 조회
        query = db.query(DocumentChunkDB).filter(
            DocumentChunkDB.dataset_id == dataset_id
        )
        
        if scope == "unclassified":
            query = query.filter(DocumentChunkDB.category_id == None)
        elif scope == "classified":
            query = query.filter(DocumentChunkDB.category_id != None)
        elif scope == "category" and category_id:
            query = query.filter(DocumentChunkDB.category_id == category_id)
        
        chunks = query.all()
        total = len(chunks)
        success_count = 0
        failed_count = 0
        
        for i in range(0, total, batch_size):
            batch = chunks[i:i + batch_size]
            
            for chunk in batch:
                try:
                    enhanced = await _enhance_single_chunk(chunk, mode, llm_service)
                    
                    # DB 업데이트
                    chunk.enhanced_content = enhanced["content"]
                    chunk.enhancement_metadata = {
                        "mode": mode,
                        "enhanced_at": datetime.now().isoformat(),
                        "original_length": len(chunk.content),
                        "enhanced_length": len(enhanced["content"]),
                        **enhanced.get("metadata", {})
                    }
                    db.commit()
                    
                    success_count += 1
                except Exception as e:
                    logger.error(f"청크 {chunk.id} 강화 실패: {e}")
                    failed_count += 1
                    db.rollback()
            
            # 진행 상황 업데이트
            processed = min(i + batch_size, total)
            _enhancement_progress[progress_key].update({
                "processed": processed,
                "success": success_count,
                "failed": failed_count,
                "progress_percent": int((processed / total) * 100),
                "status_text": f"처리 중... {processed}/{total}"
            })
        
        # 완료
        _enhancement_progress[progress_key].update({
            "status": "completed",
            "progress_percent": 100,
            "status_text": f"완료! 성공: {success_count}, 실패: {failed_count}"
        })
    except Exception as e:
        logger.error(f"강화 처리 실패: {e}")
        _enhancement_progress[progress_key].update({
            "status": "failed",
            "status_text": f"오류 발생: {str(e)}"
        })
    finally:
        db.close()


async def _enhance_single_chunk(chunk: DocumentChunkDB, mode: str, llm_service) -> dict:
    """단일 청크 강화"""
    prompts = {
        "summarize": f"""다음 텍스트를 더 명확하고 간결하게 개선해주세요. 핵심 내용은 유지하되 불필요한 부분은 제거하고 가독성을 높여주세요.

중요: 개선된 텍스트만 반환하세요. 설명이나 이유는 포함하지 마세요.

원본 텍스트:
{chunk.content}

개선된 텍스트:""",
        
        "expand": f"""다음 텍스트에 관련 컨텍스트와 배경 정보를 추가하여 더 풍부하고 이해하기 쉬운 내용으로 확장해주세요.

중요: 확장된 텍스트만 반환하세요. 설명이나 추가 설명은 포함하지 마세요.

원본 텍스트:
{chunk.content}

확장된 텍스트:""",
        
        "examples": f"""다음 텍스트와 관련된 구체적인 예시를 2-3개 생성해주세요. 각 예시는 한 문장으로 작성하세요.

중요: 예시만 반환하세요. 번호나 라벨 없이 예시 내용만 작성하세요.

원본 텍스트:
{chunk.content}

예시:""",
        
        "qa": f"""다음 텍스트를 기반으로 질문-답변 쌍을 생성해주세요.

중요: 질문과 답변만 반환하세요. Q1, A1 같은 라벨은 포함하지 마세요.

원본 텍스트:
{chunk.content}

질문-답변:""",
        
        "keywords": f"""다음 텍스트에서 중요한 키워드를 추출해주세요.

중요: 키워드만 쉼표로 구분하여 반환하세요. 설명이나 추가 텍스트는 포함하지 마세요.

원본 텍스트:
{chunk.content}

키워드:"""
    }
    
    prompt = prompts.get(mode, prompts["summarize"])
    response = await llm_service.generate_response(prompt)
    
    # 응답 정리 - 불필요한 설명 제거
    content = response.strip()
    
    # 프롬프트에서 요청한 형식이 아닌 설명 제거
    lines = content.split("\n")
    cleaned_lines = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # 설명성 문구 제거
        skip_patterns = [
            "개선된 텍스트:",
            "확장된 텍스트:",
            "예시:",
            "질문-답변:",
            "키워드:",
            "관련 예시:",
            "Q1:", "Q2:", "A1:", "A2:",
            "질문:", "답변:",
            "원본 텍스트:",
            "다음은",
            "위 텍스트",
            "이 텍스트"
        ]
        
        should_skip = False
        for pattern in skip_patterns:
            if pattern.lower() in line.lower():
                should_skip = True
                break
        
        if not should_skip:
            cleaned_lines.append(line)
    
    content = "\n".join(cleaned_lines).strip()
    
    # 메타데이터 추출 (예시, Q&A 등)
    metadata = {}
    if mode == "examples":
        examples = [line for line in cleaned_lines if line and not any(p in line.lower() for p in ["예시", "example"])]
        metadata["examples"] = examples[:3]  # 최대 3개
    elif mode == "qa":
        # Q&A 파싱 (라벨 없이 질문-답변 쌍 추출)
        qa_pairs = []
        for i in range(0, len(cleaned_lines) - 1, 2):
            if i + 1 < len(cleaned_lines):
                qa_pairs.append({
                    "question": cleaned_lines[i],
                    "answer": cleaned_lines[i + 1]
                })
        metadata["qa_pairs"] = qa_pairs[:2]  # 최대 2개
    elif mode == "keywords":
        # 쉼표로 구분된 키워드 추출
        keywords = []
        for line in cleaned_lines:
            keywords.extend([k.strip() for k in line.split(",") if k.strip()])
        metadata["keywords"] = keywords[:10]  # 최대 10개
    
    return {
        "content": content,
        "metadata": metadata
    }


@router.get("/configs/{config_id}/enhancement-progress")
async def get_enhancement_progress(config_id: int):
    """강화 진행 상황 조회"""
    progress_key = f"enhance_{config_id}"
    progress = _enhancement_progress.get(progress_key, {
        "status": "not_started",
        "progress_percent": 0,
        "status_text": "강화가 시작되지 않았습니다."
    })
    
    return progress
