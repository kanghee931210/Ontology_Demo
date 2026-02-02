from sqlalchemy import create_engine, Column, Integer, String, DateTime, JSON, Text, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

# SQLite 데이터베이스 경로
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./cs_classification.db")

# SQLite 비동기 지원을 위한 설정
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class OntologyDB(Base):
    __tablename__ = "ontologies"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    description = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.now)

class CategoryDB(Base):
    __tablename__ = "categories"
    
    id = Column(Integer, primary_key=True, index=True)
    ontology_id = Column(Integer, nullable=False, index=True)  # 온톨로지 ID
    name = Column(String, nullable=False, index=True)
    description = Column(String, nullable=True)
    examples = Column(JSON, nullable=True)  # JSON 배열로 저장
    created_at = Column(DateTime, default=datetime.now)

class DatasetDB(Base):
    __tablename__ = "datasets"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    filename = Column(String, nullable=False)
    file_type = Column(String, nullable=False)  # 'csv' or 'excel'
    row_count = Column(Integer, default=0)
    column_count = Column(Integer, default=0)
    columns = Column(JSON, nullable=True)  # 컬럼명 리스트
    created_at = Column(DateTime, default=datetime.now)

class DataRowDB(Base):
    __tablename__ = "data_rows"
    
    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, nullable=False, index=True)
    row_index = Column(Integer, nullable=False)  # 원본 파일의 행 번호
    data = Column(JSON, nullable=False)  # 행 데이터를 JSON으로 저장
    created_at = Column(DateTime, default=datetime.now)

class ClassificationResultDB(Base):
    __tablename__ = "classification_results"
    
    id = Column(Integer, primary_key=True, index=True)
    text = Column(Text, nullable=False)  # 분류한 CS 문의 텍스트
    category_name = Column(String, nullable=False, index=True)  # 분류된 카테고리명
    confidence_score = Column(Integer, nullable=False)  # 신뢰도 점수 (0~100)
    reasoning = Column(Text, nullable=True)  # 분류 이유
    created_at = Column(DateTime, default=datetime.now, index=True)

class APIUsageLogDB(Base):
    """API 사용량 로그 테이블"""
    __tablename__ = "api_usage_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    model_type = Column(String, nullable=False, index=True)  # 'gemini' or 'openai'
    model_name = Column(String, nullable=False)  # 실제 모델명
    operation = Column(String, nullable=False, index=True)  # 'classify', 'generate_description', 'generate_examples', 'review'
    input_tokens = Column(Integer, default=0)  # 입력 토큰 수 (추정)
    output_tokens = Column(Integer, default=0)  # 출력 토큰 수 (추정)
    estimated_cost = Column(Float, default=0.0)  # 예상 비용 (USD)
    success = Column(Integer, default=1)  # 성공 여부 (1: 성공, 0: 실패)
    error_message = Column(Text, nullable=True)  # 에러 메시지 (실패 시)
    created_at = Column(DateTime, default=datetime.now, index=True)

# --- [★ 관계의 매듭 (Knot): OntologyEdge] ---
class OntologyEdgeDB(Base):
    """온톨로지 카테고리 간의 관계를 저장하는 테이블"""
    __tablename__ = "ontology_edges"
    
    id = Column(Integer, primary_key=True, index=True)
    source_category_id = Column(Integer, nullable=False, index=True)  # 출발 카테고리
    target_category_id = Column(Integer, nullable=False, index=True)  # 도착 카테고리
    relation_type = Column(String, nullable=False)  # causes, relates_to, prevents, leads_to
    weight = Column(Float, default=1.0)  # 관계 강도 (0.0 ~ 1.0)
    description = Column(String, nullable=True)  # 관계 설명
    created_at = Column(DateTime, default=datetime.now)

# --- [테이블 매핑 (Bridge): TableMapping] ---
class TableMappingDB(Base):
    """물리 테이블과 온톨로지 카테고리의 매핑"""
    __tablename__ = "table_mappings"
    
    id = Column(Integer, primary_key=True, index=True)
    physical_table_name = Column(String, nullable=False)  # 실제 테이블명
    target_category_id = Column(Integer, nullable=False, index=True)  # 매핑된 카테고리 ID
    mapping_reason = Column(String, nullable=True)  # 매핑 이유
    created_at = Column(DateTime, default=datetime.now)

# --- [항해 일지 (Logbook): InsightReport] ---
class InsightReportDB(Base):
    """인사이트 분석 결과를 저장하는 테이블"""
    __tablename__ = "insight_reports"
    
    id = Column(Integer, primary_key=True, index=True)
    ontology_id = Column(Integer, nullable=True, index=True)  # 관련 온톨로지
    target_category_id = Column(Integer, nullable=True)  # 분석 대상 카테고리
    summary = Column(Text, nullable=False)  # 인사이트 요약
    trace_path = Column(JSON, nullable=True)  # 추적 경로 [{"node_id": 1, "name": "배송", "value": 50}]
    created_at = Column(DateTime, default=datetime.now, index=True)

# --- [공통 닻 (Common Anchor): OntologyAnchor] ---
class OntologyAnchorDB(Base):
    """두 온톨로지(데이터셋)를 잇는 물리적 조인 키 정의"""
    __tablename__ = "ontology_anchors"
    
    id = Column(Integer, primary_key=True, index=True)
    ontology_id_1 = Column(Integer, nullable=False, index=True)
    column_name_1 = Column(String, nullable=False)  # 예: order_id
    ontology_id_2 = Column(Integer, nullable=False, index=True)
    column_name_2 = Column(String, nullable=False)  # 예: ref_no
    description = Column(String, nullable=True)  # 조인 설명
    created_at = Column(DateTime, default=datetime.now)

# --- [온톨로지 간 연결 (Cross-Ontology Edge)] ---
class CrossOntologyEdgeDB(Base):
    """서로 다른 온톨로지 간의 카테고리 연결"""
    __tablename__ = "cross_ontology_edges"
    
    id = Column(Integer, primary_key=True, index=True)
    source_ontology_id = Column(Integer, nullable=False, index=True)
    source_category_id = Column(Integer, nullable=False)
    target_ontology_id = Column(Integer, nullable=False, index=True)
    target_category_id = Column(Integer, nullable=False)
    relation_type = Column(String, nullable=False)  # causes, same_as, relates_to
    weight = Column(Float, default=1.0)
    description = Column(String, nullable=True)
    ai_suggested = Column(Integer, default=0)  # AI가 제안한 연결인지 (1: 예, 0: 아니오)
    approved = Column(Integer, default=1)  # 사용자 승인 여부
    created_at = Column(DateTime, default=datetime.now)


# --- [온톨로지 간 의미적 관계] ---
class OntologyRelationDB(Base):
    __tablename__ = "ontology_relations"
    
    id = Column(Integer, primary_key=True, index=True)
    ontology_id_1 = Column(Integer, nullable=False, index=True)
    ontology_id_2 = Column(Integer, nullable=False, index=True)
    relation_type = Column(String, nullable=False)  # related_to, complements, overlaps, depends_on, independent
    similarity = Column(Float, default=0.0)  # 0~1 사이 유사도
    description = Column(String, nullable=True)  # 관계 설명
    created_at = Column(DateTime, default=datetime.now)


# --- [RAG 문서 청크] ---
class DocumentChunkDB(Base):
    """RAG용 문서 청크 테이블"""
    __tablename__ = "document_chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, nullable=False, index=True)  # 원본 데이터셋 ID
    data_row_id = Column(Integer, nullable=False, index=True)  # 원본 DataRow ID
    chunk_index = Column(Integer, nullable=False)  # 청크 순서
    content = Column(Text, nullable=False)  # 청크 내용
    enhanced_content = Column(Text, nullable=True)  # LLM으로 강화된 내용
    enhancement_metadata = Column(JSON, nullable=True)  # 강화 메타데이터 (모드, 타임스탬프 등)
    chunk_metadata = Column(JSON, nullable=True)  # 메타데이터 (출처, 페이지 등)
    embedding = Column(JSON, nullable=True)  # 임베딩 벡터 (나중에 사용)
    category_id = Column(Integer, nullable=True, index=True)  # 분류된 카테고리 (온톨로지 기능)
    category_name = Column(String, nullable=True)  # 분류된 카테고리명
    created_at = Column(DateTime, default=datetime.now)


# --- [RAG 구성 정보] ---
class RAGConfigDB(Base):
    """RAG 구성 정보 저장"""
    __tablename__ = "rag_configs"
    
    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, nullable=False, index=True)
    name = Column(String, nullable=False)  # RAG 구성 이름
    chunk_size = Column(Integer, default=500)
    chunk_overlap = Column(Integer, default=50)
    total_chunks = Column(Integer, default=0)
    ontology_id = Column(Integer, nullable=True)  # 연결된 온톨로지
    classified_chunks = Column(Integer, default=0)  # 분류된 청크 수
    vector_store_id = Column(String, nullable=True)  # ChromaDB collection ID
    vector_store_type = Column(String, default="chroma")  # 벡터 DB 유형
    status = Column(String, default="created")  # created, chunked, classified, vectorized, ready
    ai_review = Column(JSON, nullable=True)  # AI 키 가이드 결과
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


# --- [RAG 쿼리 로그] ---
class RAGQueryLogDB(Base):
    """RAG 쿼리 히스토리"""
    __tablename__ = "rag_query_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    rag_config_id = Column(Integer, nullable=False, index=True)
    query = Column(Text, nullable=False)  # 사용자 질문
    mode = Column(String, default="basic")  # basic, ontology
    retrieved_chunks = Column(JSON, nullable=True)  # 검색된 청크 정보
    related_categories = Column(JSON, nullable=True)  # 온톨로지 모드에서 관련 카테고리
    response = Column(Text, nullable=True)  # LLM 응답
    latency_ms = Column(Integer, nullable=True)  # 응답 시간
    created_at = Column(DateTime, default=datetime.now)


# 데이터베이스 테이블 생성
def init_db():
    Base.metadata.create_all(bind=engine)
    # 기존 테이블에 새 컬럼 추가 (마이그레이션)
    _migrate_database()


def _migrate_database():
    """데이터베이스 마이그레이션 (기존 테이블에 새 컬럼 추가)"""
    from sqlalchemy import text
    
    conn = engine.connect()
    try:
        # document_chunks 테이블에 enhanced_content 컬럼 추가
        try:
            conn.execute(text("ALTER TABLE document_chunks ADD COLUMN enhanced_content TEXT"))
            conn.commit()
            print("✓ document_chunks.enhanced_content 컬럼 추가 완료")
        except Exception as e:
            if "duplicate column name" not in str(e).lower():
                print(f"⚠ enhanced_content 컬럼 추가 실패 (이미 존재할 수 있음): {e}")
        
        # document_chunks 테이블에 enhancement_metadata 컬럼 추가
        try:
            conn.execute(text("ALTER TABLE document_chunks ADD COLUMN enhancement_metadata JSON"))
            conn.commit()
            print("✓ document_chunks.enhancement_metadata 컬럼 추가 완료")
        except Exception as e:
            if "duplicate column name" not in str(e).lower():
                print(f"⚠ enhancement_metadata 컬럼 추가 실패 (이미 존재할 수 있음): {e}")
        
    except Exception as e:
        print(f"⚠ 마이그레이션 중 오류 (무시 가능): {e}")
    finally:
        conn.close()

# 데이터베이스 세션 의존성
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
