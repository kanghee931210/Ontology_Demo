# RAG API 사용법 가이드

## 목차
1. [개요](#개요)
2. [기본 설정](#기본-설정)
3. [RAG 구성 관리](#rag-구성-관리)
4. [RAG 쿼리 API](#rag-쿼리-api)
5. [AI Key 검토 API](#ai-key-검토-api)
6. [쿼리 히스토리 조회](#쿼리-히스토리-조회)
7. [청크 강화 API](#청크-강화-api)
8. [예시 코드](#예시-코드)
9. [에러 처리](#에러-처리)

---

## 개요

RAG (Retrieval-Augmented Generation) API는 문서를 벡터화하여 검색하고, 검색된 내용을 기반으로 LLM이 답변을 생성하는 시스템입니다.

### 주요 기능
- **기본 RAG**: 청크 유사도 기반 검색
- **온톨로지 RAG**: 카테고리 관계를 활용한 확장 검색
- **AI Key**: RAG 데이터 품질 검토 및 가이드 제공

### API 베이스 URL
```
http://localhost:8000/api/rag
```

---

## 기본 설정

### 1. RAG 구성 생성

RAG를 사용하기 위해서는 먼저 RAG 구성을 생성해야 합니다.

**엔드포인트**: `POST /api/rag/configs`

**요청 본문**:
```json
{
  "dataset_id": 1,
  "name": "내 RAG 구성",
  "chunk_size": 500,
  "chunk_overlap": 50,
  "ontology_id": null
}
```

**파라미터 설명**:
- `dataset_id` (필수): 데이터셋 ID
- `name` (필수): RAG 구성 이름
- `chunk_size` (선택, 기본값: 500): 청크 크기 (문자 수)
- `chunk_overlap` (선택, 기본값: 50): 청크 간 오버랩 크기
- `ontology_id` (선택): 온톨로지 ID (온톨로지 RAG 사용 시 필요)

**응답 예시**:
```json
{
  "id": 1,
  "dataset_id": 1,
  "name": "내 RAG 구성",
  "chunk_size": 500,
  "chunk_overlap": 50,
  "total_chunks": 0,
  "ontology_id": null,
  "classified_chunks": 0,
  "vector_store_id": null,
  "status": "pending"
}
```

### 2. 문서 청크 분할

문서를 검색 가능한 청크로 분할합니다.

**엔드포인트**: `POST /api/data/chunk`

**요청 본문**:
```json
{
  "dataset_id": 1,
  "chunk_size": 500,
  "chunk_overlap": 50
}
```

### 3. 청크 분류 (온톨로지 RAG 사용 시)

온톨로지 RAG를 사용하려면 청크를 카테고리로 분류해야 합니다.

**엔드포인트**: `POST /api/data/classify-chunks`

**요청 본문**:
```json
{
  "dataset_id": 1,
  "ontology_id": 1,
  "batch_size": 5
}
```

### 4. 벡터화

청크를 벡터로 변환하여 벡터 DB에 저장합니다.

**엔드포인트**: `POST /api/rag/configs/{config_id}/vectorize`

**응답**:
```json
{
  "message": "벡터화가 시작되었습니다.",
  "config_id": 1
}
```

**진행 상황 확인**: `GET /api/rag/configs/{config_id}/vectorize/progress`

---

## RAG 구성 관리

### RAG 구성 목록 조회

**엔드포인트**: `GET /api/rag/configs?dataset_id={dataset_id}`

**응답 예시**:
```json
{
  "configs": [
    {
      "id": 1,
      "dataset_id": 1,
      "name": "내 RAG 구성",
      "chunk_size": 500,
      "chunk_overlap": 50,
      "total_chunks": 100,
      "ontology_id": 1,
      "classified_chunks": 85,
      "vector_store_id": "rag_config_1",
      "status": "ready"
    }
  ]
}
```

### RAG 구성 조회

**엔드포인트**: `GET /api/rag/configs/{config_id}`

### RAG 구성 업데이트

**엔드포인트**: `PUT /api/rag/configs/{config_id}`

**요청 본문**:
```json
{
  "name": "업데이트된 이름",
  "chunk_size": 600,
  "chunk_overlap": 60,
  "ontology_id": 1
}
```

---

## RAG 쿼리 API

### 기본 RAG 쿼리

**엔드포인트**: `POST /api/rag/query`

**요청 본문**:
```json
{
  "rag_config_id": 1,
  "query": "고객 문의 처리 방법은?",
  "mode": "basic",
  "top_k": 5
}
```

**파라미터 설명**:
- `rag_config_id` (필수): RAG 구성 ID
- `query` (필수): 검색할 질문
- `mode` (선택, 기본값: "basic"): RAG 모드 ("basic" 또는 "ontology")
- `top_k` (선택, 기본값: 5): 반환할 최대 청크 수

**응답 예시**:
```json
{
  "query": "고객 문의 처리 방법은?",
  "mode": "basic",
  "answer": "고객 문의 처리는 다음과 같은 절차로 진행됩니다:\n\n1. 고객 문의 접수\n2. 문의 내용 분석\n3. 적절한 담당자 배정\n4. 답변 작성 및 전달\n5. 후속 조치",
  "retrieved_chunks": [
    {
      "chunk_id": 1,
      "content": "고객 문의 처리 절차는...",
      "score": 0.85,
      "metadata": {
        "document_id": 1,
        "chunk_index": 0
      }
    },
    {
      "chunk_id": 2,
      "content": "문의 접수 후...",
      "score": 0.82,
      "metadata": {
        "document_id": 1,
        "chunk_index": 1
      }
    }
  ],
  "related_categories": null,
  "latency_ms": 1234
}
```

### 온톨로지 RAG 쿼리

온톨로지 RAG는 카테고리 관계를 활용하여 더 정확한 검색을 수행합니다.

**요청 본문**:
```json
{
  "rag_config_id": 1,
  "query": "환불 정책에 대해 알려주세요",
  "mode": "ontology",
  "top_k": 5
}
```

**응답 예시**:
```json
{
  "query": "환불 정책에 대해 알려주세요",
  "mode": "ontology",
  "answer": "환불 정책은 다음과 같습니다...",
  "retrieved_chunks": [
    {
      "chunk_id": 5,
      "content": "환불 정책은 구매 후 7일 이내...",
      "score": 0.92,
      "category": "환불/교환",
      "metadata": {
        "document_id": 2,
        "chunk_index": 3,
        "category_id": 5
      }
    }
  ],
  "related_categories": [
    {
      "category_id": 5,
      "category_name": "환불/교환",
      "chunk_count": 3,
      "avg_score": 0.89
    },
    {
      "category_id": 8,
      "category_name": "정책",
      "chunk_count": 2,
      "avg_score": 0.85
    }
  ],
  "latency_ms": 1567
}
```

**온톨로지 RAG의 특징**:
- 카테고리 관계를 활용하여 관련 카테고리의 청크도 검색
- `related_categories` 필드에 관련 카테고리 정보 포함
- 각 청크에 `category` 정보 포함

---

## AI Key 검토 API

RAG 데이터의 품질을 검토하고 개선 가이드를 제공합니다.

**엔드포인트**: `POST /api/rag/ai-review`

**요청 본문**:
```json
{
  "rag_config_id": 1
}
```

**응답 예시**:
```json
{
  "score": 0.85,
  "status": "good",
  "message": "RAG 데이터 품질이 양호합니다.",
  "recommendations": [
    "일부 청크의 길이가 짧습니다. chunk_size를 조정하는 것을 고려해보세요.",
    "분류되지 않은 청크가 15% 있습니다. 청크 분류를 완료하면 검색 정확도가 향상됩니다."
  ],
  "statistics": {
    "total_chunks": 100,
    "classified_chunks": 85,
    "avg_chunk_size": 485,
    "classification_rate": 0.85
  }
}
```

---

## 쿼리 히스토리 조회

이전에 실행한 RAG 쿼리들의 히스토리를 조회할 수 있습니다.

**엔드포인트**: `GET /api/rag/configs/{config_id}/history?limit=20`

**파라미터**:
- `config_id` (경로): RAG 구성 ID
- `limit` (쿼리, 선택, 기본값: 20): 반환할 최대 히스토리 수

**응답 예시**:
```json
[
  {
    "id": 1,
    "query": "고객 문의 처리 방법은?",
    "mode": "basic",
    "response": "고객 문의 처리는 다음과 같은 절차로...",
    "latency_ms": 1234,
    "created_at": "2024-01-23T10:30:00"
  },
  {
    "id": 2,
    "query": "환불 정책에 대해 알려주세요",
    "mode": "ontology",
    "response": "환불 정책은 다음과 같습니다...",
    "latency_ms": 1567,
    "created_at": "2024-01-23T10:25:00"
  }
]
```

---

## 청크 강화 API

청크 내용을 LLM을 사용하여 요약, 확장, 예시 추가, Q&A 생성, 키워드 추출 등의 방식으로 강화할 수 있습니다.

**엔드포인트**: `POST /api/rag/enhance-chunks`

**요청 본문**:
```json
{
  "rag_config_id": 1,
  "mode": "summarize",
  "scope": "all",
  "category_id": null,
  "batch_size": 10
}
```

**파라미터 설명**:
- `rag_config_id` (필수): RAG 구성 ID
- `mode` (필수): 강화 모드
  - `summarize`: 요약
  - `expand`: 확장
  - `examples`: 예시 추가
  - `qa`: Q&A 생성
  - `keywords`: 키워드 추출
- `scope` (필수): 강화 범위
  - `all`: 모든 청크
  - `unclassified`: 분류되지 않은 청크
  - `classified`: 분류된 청크
  - `category`: 특정 카테고리 청크
- `category_id` (선택): `scope`가 `category`일 때 사용할 카테고리 ID
- `batch_size` (선택, 기본값: 10): 배치 크기

**응답 예시**:
```json
{
  "message": "100개 청크 강화를 시작했습니다.",
  "total_chunks": 100
}
```

**진행 상황 확인**: `GET /api/rag/configs/{config_id}/enhancement-progress`

**진행 상황 응답 예시**:
```json
{
  "status": "processing",
  "total": 100,
  "processed": 45,
  "success": 43,
  "failed": 2,
  "progress_percent": 45,
  "status_text": "강화 진행 중... (45/100)"
}
```

---

## 예시 코드

### Python (requests)

```python
import requests

# API 베이스 URL
BASE_URL = "http://localhost:8000/api/rag"

# 1. RAG 구성 생성
config_data = {
    "dataset_id": 1,
    "name": "내 RAG 구성",
    "chunk_size": 500,
    "chunk_overlap": 50,
    "ontology_id": 1
}
response = requests.post(f"{BASE_URL}/configs", json=config_data)
config = response.json()
config_id = config["id"]

# 2. 벡터화 실행
vectorize_response = requests.post(f"{BASE_URL}/configs/{config_id}/vectorize")
print(vectorize_response.json())

# 3. RAG 쿼리 실행 (기본 모드)
query_data = {
    "rag_config_id": config_id,
    "query": "고객 문의 처리 방법은?",
    "mode": "basic",
    "top_k": 5
}
query_response = requests.post(f"{BASE_URL}/query", json=query_data)
result = query_response.json()

print(f"답변: {result['answer']}")
print(f"검색된 청크 수: {len(result['retrieved_chunks'])}")
print(f"응답 시간: {result['latency_ms']}ms")

# 4. 온톨로지 RAG 쿼리
ontology_query_data = {
    "rag_config_id": config_id,
    "query": "환불 정책에 대해 알려주세요",
    "mode": "ontology",
    "top_k": 5
}
ontology_response = requests.post(f"{BASE_URL}/query", json=ontology_query_data)
ontology_result = ontology_response.json()

print(f"답변: {ontology_result['answer']}")
if ontology_result.get('related_categories'):
    print(f"관련 카테고리: {len(ontology_result['related_categories'])}개")

# 5. 쿼리 히스토리 조회
history_response = requests.get(f"{BASE_URL}/configs/{config_id}/history?limit=10")
history = history_response.json()
print(f"히스토리 수: {len(history)}")

# 6. 청크 강화 시작
enhance_data = {
    "rag_config_id": config_id,
    "mode": "summarize",
    "scope": "all",
    "batch_size": 10
}
enhance_response = requests.post(f"{BASE_URL}/enhance-chunks", json=enhance_data)
print(enhance_response.json())

# 7. 강화 진행 상황 확인
progress_response = requests.get(f"{BASE_URL}/configs/{config_id}/enhancement-progress")
progress = progress_response.json()
print(f"진행률: {progress.get('progress_percent', 0)}%")
```

### JavaScript (fetch)

```javascript
const BASE_URL = 'http://localhost:8000/api/rag';

// 1. RAG 구성 생성
async function createRAGConfig() {
  const response = await fetch(`${BASE_URL}/configs`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      dataset_id: 1,
      name: '내 RAG 구성',
      chunk_size: 500,
      chunk_overlap: 50,
      ontology_id: 1
    })
  });
  return await response.json();
}

// 2. RAG 쿼리 실행
async function queryRAG(configId, query, mode = 'basic') {
  const response = await fetch(`${BASE_URL}/query`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      rag_config_id: configId,
      query: query,
      mode: mode,
      top_k: 5
    })
  });
  return await response.json();
}

// 3. 쿼리 히스토리 조회
async function getQueryHistory(configId, limit = 20) {
  const response = await fetch(`${BASE_URL}/configs/${configId}/history?limit=${limit}`);
  return await response.json();
}

// 4. 청크 강화 시작
async function enhanceChunks(configId, mode = 'summarize', scope = 'all', batchSize = 10) {
  const response = await fetch(`${BASE_URL}/enhance-chunks`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      rag_config_id: configId,
      mode: mode,
      scope: scope,
      batch_size: batchSize
    })
  });
  return await response.json();
}

// 5. 강화 진행 상황 확인
async function getEnhancementProgress(configId) {
  const response = await fetch(`${BASE_URL}/configs/${configId}/enhancement-progress`);
  return await response.json();
}

// 사용 예시
(async () => {
  const config = await createRAGConfig();
  console.log('RAG 구성 생성:', config);
  
  const result = await queryRAG(config.id, '고객 문의 처리 방법은?', 'basic');
  console.log('답변:', result.answer);
  console.log('검색된 청크:', result.retrieved_chunks);
  
  // 히스토리 조회
  const history = await getQueryHistory(config.id);
  console.log('쿼리 히스토리:', history);
  
  // 청크 강화
  const enhanceResult = await enhanceChunks(config.id, 'summarize', 'all');
  console.log('강화 시작:', enhanceResult);
})();
```

### cURL

```bash
# RAG 구성 생성
curl -X POST "http://localhost:8000/api/rag/configs" \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_id": 1,
    "name": "내 RAG 구성",
    "chunk_size": 500,
    "chunk_overlap": 50,
    "ontology_id": 1
  }'

# RAG 쿼리 실행 (기본 모드)
curl -X POST "http://localhost:8000/api/rag/query" \
  -H "Content-Type: application/json" \
  -d '{
    "rag_config_id": 1,
    "query": "고객 문의 처리 방법은?",
    "mode": "basic",
    "top_k": 5
  }'

# RAG 쿼리 실행 (온톨로지 모드)
curl -X POST "http://localhost:8000/api/rag/query" \
  -H "Content-Type: application/json" \
  -d '{
    "rag_config_id": 1,
    "query": "환불 정책에 대해 알려주세요",
    "mode": "ontology",
    "top_k": 5
  }'

# AI Key 검토
curl -X POST "http://localhost:8000/api/rag/ai-review" \
  -H "Content-Type: application/json" \
  -d '{
    "rag_config_id": 1
  }'

# 쿼리 히스토리 조회
curl -X GET "http://localhost:8000/api/rag/configs/1/history?limit=20"

# 청크 강화 시작
curl -X POST "http://localhost:8000/api/rag/enhance-chunks" \
  -H "Content-Type: application/json" \
  -d '{
    "rag_config_id": 1,
    "mode": "summarize",
    "scope": "all",
    "batch_size": 10
  }'

# 청크 강화 진행 상황 확인
curl -X GET "http://localhost:8000/api/rag/configs/1/enhancement-progress"
```

---

## 에러 처리

### 일반적인 에러 코드

| 상태 코드 | 설명 | 해결 방법 |
|---------|------|---------|
| 400 | 잘못된 요청 | 요청 파라미터 확인 |
| 404 | 리소스를 찾을 수 없음 | RAG 구성 ID 확인 |
| 500 | 서버 오류 | 서버 로그 확인 |

### 주요 에러 메시지

**벡터 스토어가 생성되지 않았습니다**
```
{
  "detail": "벡터 스토어가 생성되지 않았습니다. 먼저 벡터화를 실행해주세요."
}
```
**해결 방법**: 벡터화 API를 먼저 호출해야 합니다.

**RAG 구성을 찾을 수 없습니다**
```
{
  "detail": "RAG 구성을 찾을 수 없습니다."
}
```
**해결 방법**: 올바른 `rag_config_id`를 사용하고 있는지 확인하세요.

**온톨로지 RAG 사용 불가**
```
{
  "detail": "온톨로지 RAG를 사용하려면 먼저 온톨로지를 선택하고 청크를 분류해야 합니다."
}
```
**해결 방법**: 
1. RAG 구성에 `ontology_id` 설정
2. 청크 분류 API 호출
3. 벡터화 실행

---

## 모드별 비교

### 기본 RAG (basic)
- **장점**: 빠른 응답 시간, 간단한 설정
- **단점**: 카테고리 관계 미활용
- **사용 시나리오**: 일반적인 문서 검색, 빠른 프로토타이핑

### 온톨로지 RAG (ontology)
- **장점**: 카테고리 관계 활용으로 더 정확한 검색, 관련 카테고리 정보 제공
- **단점**: 설정이 복잡함, 응답 시간이 약간 더 걸림
- **사용 시나리오**: 구조화된 지식 검색, 카테고리 기반 검색이 필요한 경우

---

## 성능 최적화 팁

1. **청크 크기 조정**: 문서 특성에 맞게 `chunk_size` 조정
   - 짧은 문서: 300-400자
   - 긴 문서: 500-800자

2. **top_k 값 조정**: 필요한 만큼만 검색
   - 빠른 응답: 3-5개
   - 정확한 답변: 5-10개

3. **온톨로지 RAG 사용**: 카테고리 관계가 중요한 경우 사용

4. **벡터화 상태 확인**: 벡터화가 완료된 후 쿼리 실행

---

## 추가 리소스

- API 문서: `http://localhost:8000/docs`
- Swagger UI: `http://localhost:8000/redoc`

---

## 문의 및 지원

문제가 발생하거나 질문이 있으시면 이슈를 등록해주세요.
