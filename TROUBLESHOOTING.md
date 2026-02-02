# 문제 해결 가이드

## 접속이 안 될 때 확인사항

1. **Docker 컨테이너 상태 확인**
   ```bash
   docker compose ps
   # 또는
   docker ps
   ```

2. **컨테이너 로그 확인**
   ```bash
   docker compose logs frontend
   docker compose logs backend
   ```

3. **컨테이너 재빌드**
   ```bash
   docker compose down
   docker compose up -d --build
   ```

4. **포트 확인**
   - 프론트엔드: http://localhost:3001
   - 백엔드: http://localhost:8000
   - 포트가 사용 중인지 확인: `lsof -i :3001` 또는 `lsof -i :8000`

5. **브라우저 개발자 도구 확인**
   - F12를 눌러 콘솔과 네트워크 탭에서 에러 확인
   - CORS 에러가 있는지 확인

6. **백엔드 헬스 체크**
   ```bash
   curl http://localhost:8000/health
   ```

7. **프론트엔드 직접 접속 테스트**
   ```bash
   curl http://localhost:3001
   ```

## 일반적인 문제 해결

### 문제: 컨테이너가 시작되지 않음
- Docker가 실행 중인지 확인
- 포트가 이미 사용 중인지 확인
- 로그를 확인하여 에러 메시지 확인

### 문제: 프론트엔드는 보이지만 API 호출 실패
- 백엔드가 실행 중인지 확인
- nginx 프록시 설정 확인
- 브라우저 콘솔에서 CORS 에러 확인

### 문제: 빌드 실패
- `docker compose logs frontend`로 빌드 에러 확인
- `docker compose logs backend`로 백엔드 에러 확인
- 필요한 의존성이 모두 설치되었는지 확인
