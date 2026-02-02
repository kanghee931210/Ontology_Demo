# Docker Compose를 사용한 CS 데이터 분류 서비스

## 빠른 시작

1. 환경 변수 설정 (시스템 환경 변수 또는 docker-compose.yml 직접 수정):
   
   **방법 1: 시스템 환경 변수로 설정**
   ```bash
   export OPENAI_API_KEY=your_api_key_here
   export OPENAI_MODEL=gpt-3.5-turbo  # 선택사항
   ```
   
   **방법 2: docker-compose.yml 파일에서 직접 수정**
   ```yaml
   environment:
     - OPENAI_API_KEY=your_api_key_here
     - OPENAI_MODEL=gpt-3.5-turbo
   ```

2. 서비스 시작:
```bash
docker-compose up -d
```

3. 접속:
   - 프론트엔드: http://localhost:3001
   - 백엔드 API: http://localhost:8000
   - API 문서: http://localhost:8000/docs

4. 서비스 중지:
```bash
docker-compose down
```

## 주요 명령어

- 로그 확인: `docker-compose logs -f`
- 재빌드: `docker-compose up -d --build`
- 특정 서비스 재시작: `docker-compose restart backend`
