from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from enum import Enum

class ModelType(str, Enum):
    GEMINI = "gemini"
    OPENAI = "openai"

class LLMConfig(BaseModel):
    model_type: ModelType = ModelType.GEMINI
    google_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    openai_model: Optional[str] = "gpt-3.5-turbo"
    gemini_model: Optional[str] = "gemini-2.5-flash-lite"  # 기본값 변경

class LLMConfigUpdate(BaseModel):
    model_type: Optional[ModelType] = None
    google_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    openai_model: Optional[str] = None
    gemini_model: Optional[str] = None

class Ontology(BaseModel):
    id: Optional[int] = None
    name: str
    description: Optional[str] = None
    created_at: Optional[datetime] = None

class OntologyCreate(BaseModel):
    name: str
    description: Optional[str] = None

class OntologyUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None

class Category(BaseModel):
    id: Optional[int] = None
    ontology_id: int
    name: str
    description: Optional[str] = None
    examples: Optional[List[str]] = None
    created_at: Optional[datetime] = None

class CategoryCreate(BaseModel):
    ontology_id: int
    name: str
    description: Optional[str] = None
    examples: Optional[List[str]] = None

class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    examples: Optional[List[str]] = None

class ClassificationRequest(BaseModel):
    text: str
    categories: List[Category]

class ClassificationResponse(BaseModel):
    category: str
    confidence: Optional[float] = None
    confidence_score: Optional[int] = None  # 0~100 점수
    reasoning: Optional[str] = None

class DescriptionGenerateRequest(BaseModel):
    category_name: str
    existing_description: Optional[str] = None

class DescriptionGenerateResponse(BaseModel):
    description: str

class ExampleGenerateRequest(BaseModel):
    category_name: str
    description: Optional[str] = None
    existing_examples: Optional[List[str]] = None

class ExampleGenerateResponse(BaseModel):
    examples: List[str]

class ModelInfo(BaseModel):
    name: str
    description: Optional[str] = None

class ModelsListResponse(BaseModel):
    models: List[ModelInfo]

# 데이터 관련 모델
class Dataset(BaseModel):
    id: Optional[int] = None
    name: str
    filename: str
    file_type: str
    row_count: int = 0
    column_count: int = 0
    columns: Optional[List[str]] = None
    created_at: Optional[datetime] = None

class DataRow(BaseModel):
    id: Optional[int] = None
    dataset_id: int
    row_index: int
    data: dict  # 컬럼명: 값 형태의 딕셔너리
    created_at: Optional[datetime] = None

class DatasetListResponse(BaseModel):
    datasets: List[Dataset]

class DataRowsResponse(BaseModel):
    dataset_id: int
    columns: List[str]
    rows: List[DataRow]
    total_count: int
    page: int = 1
    page_size: int = 100

# 카테고리 검토 관련 모델
class CategoryReviewSuggestion(BaseModel):
    type: str  # 'description', 'examples', 'name', 'general' 등
    priority: str  # 'high', 'medium', 'low'
    message: str
    recommendation: Optional[str] = None

class CategoryReviewRequest(BaseModel):
    category_id: Optional[int] = None
    category: Category  # 검토할 카테고리 정보

class CategoryReviewResponse(BaseModel):
    category_id: Optional[int] = None
    category_name: str
    overall_score: float  # 0.0 ~ 1.0
    suggestions: List[CategoryReviewSuggestion]
    summary: str

class AllCategoriesReviewRequest(BaseModel):
    ontology_id: int
    categories: List[Category]  # 검토할 모든 카테고리

class AllCategoriesReviewResponse(BaseModel):
    ontology_id: int
    overall_score: float  # 0.0 ~ 1.0
    suggestions: List[CategoryReviewSuggestion]
    summary: str
    category_scores: Optional[dict] = None  # 카테고리별 점수

# API 사용량 모니터링 모델
class APIUsageLog(BaseModel):
    id: Optional[int] = None
    model_type: str
    model_name: str
    operation: str
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost: float = 0.0
    success: int = 1
    error_message: Optional[str] = None
    created_at: Optional[datetime] = None

class APIUsageStats(BaseModel):
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_estimated_cost: float = 0.0
    by_operation: dict = {}  # 작업별 통계
    by_model: dict = {}  # 모델별 통계
    daily_usage: List[dict] = []  # 일별 사용량

class APIUsageResponse(BaseModel):
    stats: APIUsageStats
    recent_logs: List[APIUsageLog] = []

# --- [★ Compass: 관계 그래프 모델] ---

# 온톨로지 엣지 (관계의 매듭 - Knot)
class OntologyEdge(BaseModel):
    id: Optional[int] = None
    source_category_id: int
    target_category_id: int
    relation_type: str  # causes, relates_to, prevents, leads_to
    weight: float = 1.0
    description: Optional[str] = None
    created_at: Optional[datetime] = None

class OntologyEdgeCreate(BaseModel):
    source_category_id: int
    target_category_id: int
    relation_type: str
    weight: float = 1.0
    description: Optional[str] = None

class OntologyEdgeUpdate(BaseModel):
    relation_type: Optional[str] = None
    weight: Optional[float] = None
    description: Optional[str] = None

# 테이블 매핑 (Bridge)
class TableMapping(BaseModel):
    id: Optional[int] = None
    physical_table_name: str
    target_category_id: int
    mapping_reason: Optional[str] = None
    created_at: Optional[datetime] = None

class TableMappingCreate(BaseModel):
    physical_table_name: str
    target_category_id: int
    mapping_reason: Optional[str] = None

# 인사이트 리포트 (Logbook)
class InsightReport(BaseModel):
    id: Optional[int] = None
    ontology_id: Optional[int] = None
    target_category_id: Optional[int] = None
    summary: str
    trace_path: Optional[List[dict]] = None
    created_at: Optional[datetime] = None

# 그래프 시각화용 모델
class GraphNode(BaseModel):
    id: int
    label: str
    group: int  # ontology_id (색상 구분용)
    size: float = 20  # 노드 크기
    type: str = "category"  # category, ontology
    description: Optional[str] = None
    data_count: int = 0  # 관련 데이터 수

class GraphLink(BaseModel):
    source: int
    target: int
    label: str  # relation_type
    width: float = 2
    description: Optional[str] = None

class GraphData(BaseModel):
    nodes: List[GraphNode]
    links: List[GraphLink]

# 인사이트 추적 요청/응답
class InsightTraceRequest(BaseModel):
    target_category_id: int
    ontology_id: Optional[int] = None

class InsightTraceResponse(BaseModel):
    summary: str
    trace_path: List[dict]
    related_categories: List[str]
    insight_id: Optional[int] = None

# --- [Archipelago: 온톨로지 간 연결 모델] ---

# 공통 닻 (Common Anchor)
class OntologyAnchor(BaseModel):
    id: Optional[int] = None
    ontology_id_1: int
    column_name_1: str
    ontology_id_2: int
    column_name_2: str
    description: Optional[str] = None
    created_at: Optional[datetime] = None

class OntologyAnchorCreate(BaseModel):
    ontology_id_1: int
    column_name_1: str
    ontology_id_2: int
    column_name_2: str
    description: Optional[str] = None

# 크로스 온톨로지 엣지 (Bridge)
class CrossOntologyEdge(BaseModel):
    id: Optional[int] = None
    source_ontology_id: int
    source_category_id: int
    target_ontology_id: int
    target_category_id: int
    relation_type: str
    weight: float = 1.0
    description: Optional[str] = None
    ai_suggested: int = 0
    approved: int = 1
    created_at: Optional[datetime] = None

class CrossOntologyEdgeCreate(BaseModel):
    source_ontology_id: int
    source_category_id: int
    target_ontology_id: int
    target_category_id: int
    relation_type: str
    weight: float = 1.0
    description: Optional[str] = None

# AI Diplomat 요청/응답
class AIDiplomatRequest(BaseModel):
    ontology_id_1: int
    ontology_id_2: int

class AIDiplomatSuggestion(BaseModel):
    source_category_id: int
    source_category_name: str
    source_ontology_id: int
    target_category_id: int
    target_category_name: str
    target_ontology_id: int
    relation_type: str
    confidence: float
    reason: str

class AIDiplomatResponse(BaseModel):
    suggestions: List[AIDiplomatSuggestion]
    total_found: int

# World Map 뷰용 모델
class OntologyCluster(BaseModel):
    id: int
    name: str
    description: Optional[str] = ""
    category_count: int
    size: float
    x: Optional[float] = None
    y: Optional[float] = None

class ClusterLink(BaseModel):
    source_ontology_id: int
    target_ontology_id: int
    relation_type: Optional[str] = "related_to"
    similarity: Optional[float] = 0.5
    description: Optional[str] = ""
    width: float
    edge_count: Optional[int] = 0

class WorldMapData(BaseModel):
    clusters: List[OntologyCluster]
    links: List[ClusterLink]
