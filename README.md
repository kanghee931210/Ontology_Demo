# 온톨로지 서비스

LLM을 활용한 데이터 자동 분류 온톨로지 서비스입니다.

## 프로젝트 구조

```
tp_example/
├── backend/              # Python FastAPI 백엔드
│   ├── app/
│   │   ├── api/         # API 엔드포인트
│   │   ├── services/    # LLM 서비스
│   │   ├── main.py      # FastAPI 앱 진입점
│   │   └── models.py    # 데이터 모델
│   ├── Dockerfile       # 백엔드 Docker 이미지
│   ├── requirements.txt # Python 의존성
│   └── env.example      # 환경 변수 예시
├── frontend/            # Vue.js 프론트엔드
│   ├── src/
│   │   ├── views/       # 페이지 컴포넌트
│   │   ├── services/    # API 클라이언트
│   │   └── router/      # 라우터 설정
│   ├── Dockerfile       # 프론트엔드 Docker 이미지
│   ├── nginx.conf       # Nginx 설정
│   └── package.json     # Node.js 의존성
├── docker-compose.yml   # 개발용 Docker Compose
├── docker-compose.prod.yml # 프로덕션용 Docker Compose
├── .env.example         # 환경 변수 예시 (루트)
└── README.md
```

## 기능

1. **온톨로지 관리**: 데이터를 분류할 온톨로지를 정의하고 관리
2. **데이터 분류**: LLM을 사용하여 데이터를 자동으로 온톨로지로 분류
3. **AI 온톨로지 검토**: 생성한 온톨로지의 분류 품질을 AI가 검토하고 개선 제안 제공
4. **데이터 관리**: CSV/Excel 파일 업로드 및 빅쿼리 스타일 데이터 뷰

## 시작하기

### Docker Compose 사용 (권장)

가장 간단한 방법은 Docker Compose를 사용하는 것입니다:

1. 환경 변수 설정 (시스템 환경 변수 또는 docker-compose.yml 직접 수정):
   
   **방법 1: 시스템 환경 변수로 설정**
   ```bash
   export GOOGLE_API_KEY=your_google_api_key_here
   ```
   
   **방법 2: docker-compose.yml 파일에서 직접 수정**
   ```yaml
   environment:
     - GOOGLE_API_KEY=your_google_api_key_here
   ```

2. Docker Compose로 서비스 시작:
```bash
docker-compose up -d
```

3. 브라우저에서 접속:
   - 프론트엔드: `http://localhost:3001`
   - 백엔드 API: `http://localhost:8000`
   - API 문서: `http://localhost:8000/docs`

4. 서비스 중지:
```bash
docker-compose down
```

5. 로그 확인:
```bash
docker-compose logs -f
```

6. 특정 서비스 로그만 확인:
```bash
docker-compose logs -f backend
docker-compose logs -f frontend
```

7. 컨테이너 재빌드 (코드 변경 후):
```bash
docker-compose up -d --build
```

### 프로덕션 배포

프로덕션 환경에서는 `docker-compose.prod.yml`을 사용하세요:

```bash
docker-compose -f docker-compose.prod.yml up -d
```

프로덕션 설정은 코드 볼륨 마운트 없이 이미지만 사용합니다.

### 로컬 개발 환경 설정

#### 백엔드 설정

1. 백엔드 디렉토리로 이동:
```bash
cd backend
```

2. 가상환경 생성 및 활성화:
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

3. 의존성 설치:
```bash
pip install -r requirements.txt
```

4. 환경 변수 설정:
```bash
cp env.example .env
# .env 파일을 열어서 OPENAI_API_KEY를 설정하세요
```

5. 서버 실행:
```bash
uvicorn app.main:app --reload --port 8000
```

### 프론트엔드 설정

1. 프론트엔드 디렉토리로 이동:
```bash
cd frontend
```

2. 의존성 설치:
```bash
npm install
```

3. 개발 서버 실행:
```bash
npm run dev
```

4. 브라우저에서 `http://localhost:5173` 접속

## 사용 방법

1. **온톨로지 정의**: 
   - 메인 페이지에서 데이터를 분류할 온톨로지를 추가합니다
   - 온톨로지명과 설명을 입력하여 저장합니다

2. **데이터 분류**:
   - "분류" 페이지로 이동합니다
   - 분류할 데이터 내용을 입력합니다
   - "분류하기" 버튼을 클릭하면 LLM이 자동으로 적절한 온톨로지로 분류합니다

3. **AI 온톨로지 검토**:
   - 온톨로지 상세 화면에서 "🤖 AI Check" 버튼을 클릭합니다
   - AI가 온톨로지의 분류 품질을 검토하고 점수를 제공합니다
   - 개선 제안사항을 확인하고 적용할 수 있습니다
   - 검토 항목:
     - 온톨로지명의 명확성
     - 설명의 충분성
     - 예시의 다양성과 충분성
     - 다른 온톨로지와의 일관성

## API 엔드포인트

### 온톨로지 관리
- `GET /api/categories/` - 모든 온톨로지 조회
- `GET /api/categories/{id}` - 특정 온톨로지 조회
- `POST /api/categories/` - 새 온톨로지 생성
- `PUT /api/categories/{id}` - 온톨로지 수정
- `DELETE /api/categories/{id}` - 온톨로지 삭제

### 데이터 분류
- `POST /api/classify/` - 데이터 분류 (결과와 점수를 DB에 저장)

### 온톨로지 검토
- `POST /api/categories/review` - 온톨로지의 분류 품질 검토 및 개선 제안

### 데이터 관리
- `POST /api/data/upload` - CSV/Excel 파일 업로드
- `GET /api/data/` - 모든 데이터셋 조회
- `GET /api/data/{dataset_id}/rows` - 데이터셋의 행 데이터 조회
- `DELETE /api/data/{dataset_id}` - 데이터셋 삭제

## 기술 스택

- **백엔드**: Python, FastAPI, LangChain, Google Gemini API
- **프론트엔드**: Vue.js 3, Vue Router, Axios, Vite
- **인프라**: Docker, Docker Compose, Nginx

## Docker 사용

자세한 Docker 사용법은 [DOCKER.md](./DOCKER.md)를 참고하세요.

## 주의사항

- **Google Gemini API 키가 필요합니다.** 시스템 환경 변수로 설정하거나 `docker-compose.yml` 파일에서 직접 설정하세요.
  - Google AI Studio (https://makersuite.google.com/app/apikey)에서 API 키를 발급받을 수 있습니다.
- 현재는 SQLite 데이터베이스를 사용하여 카테고리와 데이터를 영구 저장합니다.
- 프로덕션 환경에서는 PostgreSQL 등 더 강력한 데이터베이스를 사용하는 것을 권장합니다.

## 최근 변경 사항

### AI 온톨로지 검토 기능 추가 (2024-01-23)
- **새로운 기능**: 온톨로지의 분류 품질을 AI가 검토하는 기능 추가
- **데이터 구조 변경**:
  - `CategoryReviewRequest`: 온톨로지 검토 요청 모델 추가
  - `CategoryReviewResponse`: 검토 결과 응답 모델 추가
  - `CategoryReviewSuggestion`: 개선 제안 모델 추가
- **API 엔드포인트**: `POST /api/categories/review` 추가
- **LLM 서비스**: `review_category()` 메서드 추가
- **프론트엔드**: 온톨로지 상세 모달에 "🤖 AI Check" 버튼 추가 및 검토 결과 모달 추가
- **검토 항목**:
  - 온톨로지명의 명확성
  - 설명의 충분성
  - 예시의 다양성과 충분성 (최소 3-5개 권장)
  - 다른 온톨로지와의 일관성
- **검토 결과**:
  - 전체 점수 (0.0-1.0, 100점 만점으로 표시)
  - 우선순위별 개선 제안 (높음/보통/낮음)
  - 구체적인 개선 방안 제시

### 분류 결과 저장 기능 추가 (2024-01-23)
- **새로운 기능**: 데이터 분류 시 결과와 정확도 점수를 데이터베이스에 저장
- **데이터 구조 변경**:
  - `ClassificationResultDB`: 분류 결과 저장을 위한 데이터베이스 모델 추가
    - `text`: 분류한 데이터 텍스트
    - `category_name`: 분류된 온톨로지명
    - `confidence_score`: 신뢰도 점수 (0~100 정수)
    - `reasoning`: 분류 이유
    - `created_at`: 분류 시각
  - `ClassificationResponse`: `confidence_score` 필드 추가 (0~100 점수)
- **LLM 서비스**: 분류 프롬프트에 `confidence_score` (0~100) 반환 요구사항 추가
- **API 엔드포인트**: `POST /api/classify/`에서 분류 결과를 자동으로 DB에 저장
- **프론트엔드**: 분류 결과 화면에 정확도 점수(0~100) 표시 및 색상 코딩
  - 80점 이상: 우수 (녹색)
  - 60~79점: 양호 (청색)
  - 40~59점: 보통 (노란색)
  - 40점 미만: 낮음 (빨간색)

### 서비스명 변경 및 UI 개선 (2024-01-23)
- **서비스명 변경**: "CS 분류 서비스" → "온톨로지 서비스"
- **용어 변경**: "카테고리" → "온톨로지"로 전체 변경
- **UI 개선**: 등록된 온톨로지 목록을 팬시한 카드 그리드 디자인으로 변경
  - 그라데이션 상단 바
  - 호버 시 글로우 효과
  - 설명/예시 개수 배지 표시
  - 메타 정보 표시 (설명 있음, 예시 개수)
  - 부드러운 애니메이션 및 트랜지션

## 주요 기능

- **LangChain 기반 Agent**: LangChain을 사용하여 구조화된 LLM 호출
- **자동 설명 생성**: 온톨로지명을 클릭하면 AI가 자동으로 적절한 설명 생성
- **예시 자동 생성**: 온톨로지에 대한 실제 데이터 예시를 AI가 자동 생성
- **Gemini 기반 분류**: Google Gemini를 사용한 고품질 데이터 분류
  - 분류 시 정확도 점수(0~100) 제공
  - 모든 분류 결과를 데이터베이스에 자동 저장
  - 분류 이력 추적 및 분석 가능
- **AI 온톨로지 검토**: 온톨로지의 분류 품질을 AI가 검토하고 개선 제안 제공
  - 전체 점수 (0-100점) 제공
  - 우선순위별 개선 제안 (높음/보통/낮음)
  - 구체적인 개선 방안 제시
- **데이터 관리**: CSV/Excel 파일 업로드 및 빅쿼리 스타일 테이블 뷰
