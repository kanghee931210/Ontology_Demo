# 🚢 Insight Voyager 데이터베이스 스키마

> "데이터의 바다(Deck)에서, 분류의 뼈대(Keel)를 세우고, 관계의 매듭(Knot)을 따라, AI 키(Key)를 돌려 숨겨진 보물(Insight)을 찾는다."

## 개요

- **데이터베이스**: SQLite
- **파일 위치**: `cs_classification.db`
- **ORM**: SQLAlchemy

---

## 테이블 구조

### 1. ontologies (온톨로지)

온톨로지의 메인 정보를 저장하는 테이블

| 컬럼명 | 타입 | 설명 | 제약조건 |
|--------|------|------|----------|
| `id` | Integer | 기본 키 | PK, Auto Increment |
| `name` | String | 온톨로지 이름 | NOT NULL, INDEX |
| `description` | String | 온톨로지 설명 | NULL 허용 |
| `created_at` | DateTime | 생성 일시 | 기본값: 현재 시간 |

---

### 2. categories (카테고리)

온톨로지에 속한 카테고리 정보를 저장하는 테이블

| 컬럼명 | 타입 | 설명 | 제약조건 |
|--------|------|------|----------|
| `id` | Integer | 기본 키 | PK, Auto Increment |
| `ontology_id` | Integer | 소속 온톨로지 ID | NOT NULL, INDEX, FK → ontologies.id |
| `name` | String | 카테고리 이름 | NOT NULL, INDEX |
| `description` | String | 카테고리 설명 | NULL 허용 |
| `examples` | JSON | 예시 문장 배열 | NULL 허용 |
| `created_at` | DateTime | 생성 일시 | 기본값: 현재 시간 |

**예시 데이터 (examples 컬럼)**:
```json
["환불해주세요", "취소하고 싶어요", "반품 요청합니다"]
```

---

### 3. datasets (데이터셋/데크)

업로드된 CSV/Excel 파일의 메타데이터를 저장하는 테이블

| 컬럼명 | 타입 | 설명 | 제약조건 |
|--------|------|------|----------|
| `id` | Integer | 기본 키 | PK, Auto Increment |
| `name` | String | 데이터셋 이름 | NOT NULL |
| `filename` | String | 원본 파일명 | NOT NULL |
| `file_type` | String | 파일 타입 ('csv' / 'excel') | NOT NULL |
| `row_count` | Integer | 총 행 수 | 기본값: 0 |
| `column_count` | Integer | 총 컬럼 수 | 기본값: 0 |
| `columns` | JSON | 컬럼명 리스트 | NULL 허용 |
| `created_at` | DateTime | 생성 일시 | 기본값: 현재 시간 |

**예시 데이터 (columns 컬럼)**:
```json
["id", "text", "label", "분류_결과", "분류_신뢰도"]
```

---

### 4. data_rows (데이터 행)

데이터셋의 각 행 데이터를 저장하는 테이블

| 컬럼명 | 타입 | 설명 | 제약조건 |
|--------|------|------|----------|
| `id` | Integer | 기본 키 | PK, Auto Increment |
| `dataset_id` | Integer | 소속 데이터셋 ID | NOT NULL, INDEX, FK → datasets.id |
| `row_index` | Integer | 원본 파일의 행 번호 | NOT NULL |
| `data` | JSON | 행 데이터 (컬럼:값 매핑) | NOT NULL |
| `created_at` | DateTime | 생성 일시 | 기본값: 현재 시간 |

**예시 데이터 (data 컬럼)**:
```json
{
  "id": 1,
  "text": "환불 요청합니다",
  "label": "환불",
  "분류_결과": "환불/취소",
  "분류_신뢰도": 92
}
```

---

### 5. classification_results (분류 결과)

개별 텍스트 분류 결과를 저장하는 테이블

| 컬럼명 | 타입 | 설명 | 제약조건 |
|--------|------|------|----------|
| `id` | Integer | 기본 키 | PK, Auto Increment |
| `text` | Text | 분류한 원본 텍스트 | NOT NULL |
| `category_name` | String | 분류된 카테고리명 | NOT NULL, INDEX |
| `confidence_score` | Integer | 신뢰도 점수 (0~100) | NOT NULL |
| `reasoning` | Text | 분류 이유 | NULL 허용 |
| `created_at` | DateTime | 생성 일시 | 기본값: 현재 시간, INDEX |

---

### 6. api_usage_logs (API 사용량 로그)

LLM API 호출 기록을 저장하는 테이블

| 컬럼명 | 타입 | 설명 | 제약조건 |
|--------|------|------|----------|
| `id` | Integer | 기본 키 | PK, Auto Increment |
| `model_type` | String | 모델 타입 ('gemini' / 'openai') | NOT NULL, INDEX |
| `model_name` | String | 실제 모델명 | NOT NULL |
| `operation` | String | 작업 유형 | NOT NULL, INDEX |
| `input_tokens` | Integer | 입력 토큰 수 (추정) | 기본값: 0 |
| `output_tokens` | Integer | 출력 토큰 수 (추정) | 기본값: 0 |
| `estimated_cost` | Float | 예상 비용 (USD) | 기본값: 0.0 |
| `success` | Integer | 성공 여부 (1: 성공, 0: 실패) | 기본값: 1 |
| `error_message` | Text | 에러 메시지 | NULL 허용 |
| `created_at` | DateTime | 생성 일시 | 기본값: 현재 시간, INDEX |

**operation 값**:
- `classify`: 텍스트 분류
- `generate_description`: 설명 생성
- `generate_examples`: 예시 생성
- `review_category`: 카테고리 검토
- `review_all`: 전체 카테고리 검토

---

### 7. ontology_edges (관계의 매듭 - Knot) 🆕

카테고리 간의 인과관계를 저장하는 테이블

| 컬럼명 | 타입 | 설명 | 제약조건 |
|--------|------|------|----------|
| `id` | Integer | 기본 키 | PK, Auto Increment |
| `source_category_id` | Integer | 출발 카테고리 ID | NOT NULL, INDEX, FK → categories.id |
| `target_category_id` | Integer | 도착 카테고리 ID | NOT NULL, INDEX, FK → categories.id |
| `relation_type` | String | 관계 유형 | NOT NULL |
| `weight` | Float | 관계 강도 (0.0 ~ 1.0) | 기본값: 1.0 |
| `description` | String | 관계 설명 | NULL 허용 |
| `created_at` | DateTime | 생성 일시 | 기본값: 현재 시간 |

**relation_type 값**:
- `causes`: A가 B의 원인이 됨
- `leads_to`: A가 B로 이어짐
- `relates_to`: A와 B가 관련됨
- `prevents`: A가 B를 방지함
- `includes`: A가 B를 포함함
- `depends_on`: A가 B에 의존함

---

### 8. table_mappings (테이블 매핑 - Bridge) 🆕

물리 테이블과 온톨로지 카테고리의 매핑

| 컬럼명 | 타입 | 설명 | 제약조건 |
|--------|------|------|----------|
| `id` | Integer | 기본 키 | PK, Auto Increment |
| `physical_table_name` | String | 실제 테이블명 | NOT NULL |
| `target_category_id` | Integer | 매핑된 카테고리 ID | NOT NULL, INDEX, FK → categories.id |
| `mapping_reason` | String | 매핑 이유 | NULL 허용 |
| `created_at` | DateTime | 생성 일시 | 기본값: 현재 시간 |

---

### 9. insight_reports (항해 일지 - Logbook) 🆕

AI 인사이트 분석 결과를 저장하는 테이블

| 컬럼명 | 타입 | 설명 | 제약조건 |
|--------|------|------|----------|
| `id` | Integer | 기본 키 | PK, Auto Increment |
| `ontology_id` | Integer | 관련 온톨로지 ID | NULL 허용, INDEX |
| `target_category_id` | Integer | 분석 대상 카테고리 ID | NULL 허용 |
| `summary` | Text | 인사이트 요약 | NOT NULL |
| `trace_path` | JSON | 추적 경로 스냅샷 | NULL 허용 |
| `created_at` | DateTime | 생성 일시 | 기본값: 현재 시간, INDEX |

**예시 데이터 (trace_path 컬럼)**:
```json
[
  {"node_id": 1, "name": "배송지연", "direction": "inbound", "relation": "causes", "weight": 0.8},
  {"node_id": 3, "name": "고객이탈", "direction": "outbound", "relation": "leads_to", "weight": 0.6}
]
```

---

## 테이블 관계도 (ERD)

```
                           ┌─────────────────────┐
                           │   insight_reports   │  📜 항해 일지
                           │     (Logbook)       │
                           ├─────────────────────┤
                           │ id (PK)             │
                           │ ontology_id (FK)────┼──────────┐
                           │ target_category_id  │          │
                           │ summary             │          │
                           │ trace_path (JSON)   │          │
                           │ created_at          │          │
                           └─────────────────────┘          │
                                                            │
┌─────────────────┐                                         │
│   ontologies    │  ⚓ 기본 골격 (Keel)                     │
├─────────────────┤                                         │
│ id (PK)         │◄────────────────────────────────────────┘
│ name            │
│ description     │
│ created_at      │
└────────┬────────┘
         │ 1:N
         ▼
┌─────────────────┐      ┌─────────────────────┐
│   categories    │      │   ontology_edges    │  🔗 관계의 매듭 (Knot)
├─────────────────┤      ├─────────────────────┤
│ id (PK)         │◄─────┤ source_category_id  │
│ ontology_id (FK)│      │ target_category_id  ├──┐
│ name            │◄─────┼─────────────────────┤  │
│ description     │      │ relation_type       │  │
│ examples (JSON) │      │ weight              │  │
│ created_at      │      │ description         │  │
└────────┬────────┘      │ created_at          │  │
         │               └─────────────────────┘  │
         │                                        │
         │               ┌─────────────────────┐  │
         │               │   table_mappings    │  │  🌉 테이블 매핑 (Bridge)
         │               ├─────────────────────┤  │
         └──────────────►│ target_category_id  │◄─┘
                         │ physical_table_name │
                         │ mapping_reason      │
                         │ created_at          │
                         └─────────────────────┘

┌─────────────────┐       ┌─────────────────────┐
│    datasets     │       │ classification_     │
│     (Deck)      │       │ results             │
├─────────────────┤       ├─────────────────────┤
│ id (PK)         │       │ id (PK)             │
│ name            │       │ text                │
│ filename        │       │ category_name       │
│ file_type       │       │ confidence_score    │
│ row_count       │       │ reasoning           │
│ column_count    │       │ created_at          │
│ columns (JSON)  │       └─────────────────────┘
│ created_at      │
└────────┬────────┘       ┌─────────────────────┐
         │ 1:N            │   api_usage_logs    │
         ▼                ├─────────────────────┤
┌─────────────────┐       │ id (PK)             │
│   data_rows     │       │ model_type          │
├─────────────────┤       │ model_name          │
│ id (PK)         │       │ operation           │
│ dataset_id (FK) │       │ input_tokens        │
│ row_index       │       │ output_tokens       │
│ data (JSON)     │       │ estimated_cost      │
│ created_at      │       │ success             │
└─────────────────┘       │ error_message       │
                          │ created_at          │
                          └─────────────────────┘
```

---

## 데이터 흐름

### 1. 온톨로지 생성 및 분류 (Keel)

```
1. 온톨로지 생성 → ontologies 테이블에 저장
2. 카테고리 추가 → categories 테이블에 저장 (ontology_id로 연결)
3. 설명/예시 생성 → LLM 호출 → api_usage_logs에 기록
```

### 2. 데크(데이터셋) 분류 (Deck)

```
1. 파일 업로드 → datasets 테이블에 메타데이터 저장
2. 각 행 저장 → data_rows 테이블에 JSON으로 저장
3. 분류 실행 → 
   - LLM으로 각 행 분류
   - data_rows.data에 분류 결과 컬럼 추가
   - api_usage_logs에 호출 기록
4. datasets.columns 업데이트 (새 컬럼 추가)
```

### 3. 캠퍼스 - 관계 그래프 (Knot) 🆕

```
1. 카테고리 간 관계 정의 → ontology_edges 테이블에 저장
   - source_category_id → target_category_id
   - relation_type (causes, leads_to, relates_to, etc.)
   - weight (관계 강도)

2. AI 자동 관계 생성 →
   - LLM이 카테고리 분석
   - 의미 있는 관계 자동 발견
   - ontology_edges에 저장

3. 인사이트 추적 (AI Key) →
   - 특정 카테고리 선택
   - 연결된 인바운드/아웃바운드 관계 추적
   - LLM으로 인사이트 요약 생성
   - insight_reports에 저장
```

### 4. 그래프 시각화 데이터 구조

```json
// GET /api/compass/graph 응답
{
  "nodes": [
    {"id": 1, "label": "배송지연", "group": 1, "size": 25, "type": "category"},
    {"id": 2, "label": "환불요청", "group": 1, "size": 30, "type": "category"}
  ],
  "links": [
    {"source": 1, "target": 2, "label": "causes", "width": 3}
  ]
}
```

---

## 인덱스 정보

| 테이블 | 인덱스 컬럼 |
|--------|-------------|
| ontologies | `id`, `name` |
| categories | `id`, `ontology_id`, `name` |
| datasets | `id` |
| data_rows | `id`, `dataset_id` |
| classification_results | `id`, `category_name`, `created_at` |
| api_usage_logs | `id`, `model_type`, `operation`, `created_at` |
| ontology_edges | `id`, `source_category_id`, `target_category_id` |
| table_mappings | `id`, `target_category_id` |
| insight_reports | `id`, `ontology_id`, `created_at` |

---

## API 엔드포인트 (Compass)

| 메서드 | 경로 | 설명 |
|--------|------|------|
| GET | `/api/compass/graph` | 전체 지식 그래프 데이터 |
| GET | `/api/compass/graph/ontology/{id}` | 특정 온톨로지 그래프 |
| GET | `/api/compass/edges` | 관계(엣지) 목록 |
| POST | `/api/compass/edges` | 관계 생성 |
| PUT | `/api/compass/edges/{id}` | 관계 수정 |
| DELETE | `/api/compass/edges/{id}` | 관계 삭제 |
| POST | `/api/compass/trace` | AI 인사이트 추적 |
| POST | `/api/compass/auto-edge` | AI 자동 관계 생성 |
| GET | `/api/compass/reports` | 인사이트 리포트 목록 |
| GET | `/api/compass/relation-types` | 관계 유형 목록 |
