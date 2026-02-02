# Git 커밋 및 푸시 가이드

## 목차
1. [초기 설정](#초기-설정)
2. [비트버킷에 푸시하기](#비트버킷에-푸시하기)
3. [깃허브에 푸시하기](#깃허브에-푸시하기)
4. [양쪽 모두 푸시하기](#양쪽-모두-푸시하기)
5. [일반적인 Git 명령어](#일반적인-git-명령어)

---

## 초기 설정

### 1. Git 저장소 초기화 (아직 초기화하지 않은 경우)

```bash
cd /Users/hanjinjeongbotongsin/worksp/tp_example
git init
```

### 2. .gitignore 확인

프로젝트에 `.gitignore` 파일이 있는지 확인하고, 필요시 생성합니다.

```bash
# .gitignore 파일 예시 (이미 있다면 확인만)
cat .gitignore
```

---

## 비트버킷에 푸시하기

### 1. 비트버킷 저장소 생성

1. [Bitbucket](https://bitbucket.org)에 로그인
2. "Create repository" 클릭
3. 저장소 이름 입력 (예: `ontology-service`)
4. "Create repository" 클릭

### 2. 로컬 저장소 설정

```bash
cd /Users/hanjinjeongbotongsin/worksp/tp_example

# Git 초기화 (아직 안 했다면)
git init

# 모든 파일 추가
git add .

# 첫 커밋
git commit -m "Initial commit: 온톨로지 서비스 에니에스"

# 비트버킷 원격 저장소 추가
# YOUR_USERNAME과 REPOSITORY_NAME을 실제 값으로 변경
git remote add bitbucket https://YOUR_USERNAME@bitbucket.org/YOUR_USERNAME/REPOSITORY_NAME.git

# 또는 SSH 사용 시
# git remote add bitbucket git@bitbucket.org:YOUR_USERNAME/REPOSITORY_NAME.git

# 비트버킷에 푸시
git push -u bitbucket main
# 또는 master 브랜치인 경우
# git push -u bitbucket master
```

### 3. 이후 변경사항 커밋 및 푸시

```bash
# 변경된 파일 확인
git status

# 변경사항 스테이징
git add .

# 커밋
git commit -m "커밋 메시지 작성"

# 비트버킷에 푸시
git push bitbucket main
```

---

## 깃허브에 푸시하기

### 1. 깃허브 저장소 생성

1. [GitHub](https://github.com)에 로그인
2. "New repository" 클릭
3. 저장소 이름 입력 (예: `ontology-service`)
4. "Create repository" 클릭

### 2. 로컬 저장소 설정

```bash
cd /Users/hanjinjeongbotongsin/worksp/tp_example

# Git 초기화 (아직 안 했다면)
git init

# 모든 파일 추가
git add .

# 첫 커밋
git commit -m "Initial commit: 온톨로지 서비스 에니에스"

# 깃허브 원격 저장소 추가
# YOUR_USERNAME과 REPOSITORY_NAME을 실제 값으로 변경
git remote add github https://github.com/YOUR_USERNAME/REPOSITORY_NAME.git

# 또는 SSH 사용 시
# git remote add github git@github.com:YOUR_USERNAME/REPOSITORY_NAME.git

# 깃허브에 푸시
git push -u github main
# 또는 master 브랜치인 경우
# git push -u github master
```

### 3. 이후 변경사항 커밋 및 푸시

```bash
# 변경된 파일 확인
git status

# 변경사항 스테이징
git add .

# 커밋
git commit -m "커밋 메시지 작성"

# 깃허브에 푸시
git push github main
```

---

## 양쪽 모두 푸시하기

### 방법 1: 각각 푸시 (권장)

```bash
# 비트버킷에 푸시
git push bitbucket main

# 깃허브에 푸시
git push github main
```

### 방법 2: 원격 저장소를 여러 개 추가하고 한 번에 푸시

```bash
# 원격 저장소 확인
git remote -v

# 비트버킷과 깃허브 모두 추가되어 있다면
git remote set-url --add --push origin https://YOUR_USERNAME@bitbucket.org/YOUR_USERNAME/REPOSITORY_NAME.git
git remote set-url --add --push origin https://github.com/YOUR_USERNAME/REPOSITORY_NAME.git

# 한 번에 양쪽 모두 푸시
git push origin main
```

### 방법 3: 별칭(alias) 사용

```bash
# .gitconfig에 별칭 추가
git config --global alias.pushall '!git push bitbucket && git push github'

# 사용
git pushall main
```

---

## 일반적인 Git 명령어

### 기본 명령어

```bash
# 현재 상태 확인
git status

# 변경된 파일 확인 (상세)
git diff

# 변경사항 스테이징
git add .                    # 모든 파일
git add 파일명                # 특정 파일

# 커밋
git commit -m "커밋 메시지"

# 커밋 히스토리 확인
git log

# 원격 저장소 확인
git remote -v

# 브랜치 확인
git branch

# 브랜치 생성 및 전환
git checkout -b 브랜치명

# 브랜치 전환
git checkout 브랜치명
```

### 원격 저장소 관리

```bash
# 원격 저장소 추가
git remote add 저장소이름 URL

# 원격 저장소 제거
git remote remove 저장소이름

# 원격 저장소 URL 변경
git remote set-url 저장소이름 새_URL

# 원격 저장소에서 최신 변경사항 가져오기
git fetch 저장소이름

# 원격 저장소와 병합
git pull 저장소이름 브랜치명
```

---

## 실제 사용 예시

### 시나리오: 비트버킷과 깃허브 모두에 푸시

```bash
# 1. 프로젝트 디렉토리로 이동
cd /Users/hanjinjeongbotongsin/worksp/tp_example

# 2. Git 초기화 (처음 한 번만)
git init

# 3. .gitignore 확인/생성
# (backend/.gitignore, frontend/.gitignore 등 확인)

# 4. 모든 파일 추가
git add .

# 5. 첫 커밋
git commit -m "Initial commit: 온톨로지 서비스 에니에스"

# 6. 비트버킷 원격 저장소 추가
git remote add bitbucket https://YOUR_USERNAME@bitbucket.org/YOUR_USERNAME/ontology-service.git

# 7. 깃허브 원격 저장소 추가
git remote add github https://github.com/YOUR_USERNAME/ontology-service.git

# 8. 비트버킷에 푸시
git push -u bitbucket main

# 9. 깃허브에 푸시
git push -u github main

# 10. 이후 변경사항 커밋 및 푸시
git add .
git commit -m "기능 추가: 분류 테스트 기능"
git push bitbucket main
git push github main
```

---

## 주의사항

### 1. .gitignore 확인

다음 파일들은 커밋하지 않는 것이 좋습니다:

```
# 환경 변수 파일
.env
.env.local

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
env/

# Node
node_modules/
dist/
build/

# IDE
.vscode/
.idea/
*.swp
*.swo

# 로그 파일
*.log

# 데이터베이스
*.db
*.sqlite

# 모델 파일 (용량이 큰 경우)
backend/models/
*.bin
*.safetensors

# ChromaDB
chroma_db/
```

### 2. 커밋 메시지 작성 가이드

좋은 커밋 메시지 예시:
- `feat: 분류 테스트 기능 추가`
- `fix: 분류 오류 메시지 수정`
- `docs: API 사용법 문서 추가`
- `refactor: 코드 구조 개선`
- `style: UI 스타일 수정`

### 3. 인증 설정

#### HTTPS 사용 시
- 비트버킷: App Password 사용 권장
- 깃허브: Personal Access Token 사용

#### SSH 사용 시
```bash
# SSH 키 생성 (아직 없다면)
ssh-keygen -t ed25519 -C "your_email@example.com"

# 공개 키를 비트버킷/깃허브에 등록
cat ~/.ssh/id_ed25519.pub
```

---

## 문제 해결

### 1. 인증 오류

**문제**: `fatal: Authentication failed`

**해결**:
- 비트버킷: App Password 생성 및 사용
- 깃허브: Personal Access Token 생성 및 사용
- 또는 SSH 키 사용

### 2. 브랜치 이름 불일치

**문제**: `error: src refspec main does not match any`

**해결**:
```bash
# 현재 브랜치 확인
git branch

# main 브랜치가 없다면 생성
git checkout -b main

# 또는 master 브랜치 사용
git push origin master
```

### 3. 원격 저장소 충돌

**문제**: `error: failed to push some refs`

**해결**:
```bash
# 원격 저장소의 변경사항 가져오기
git pull origin main --rebase

# 다시 푸시
git push origin main
```

---

## 빠른 참조

### 한 줄 명령어 모음

```bash
# 상태 확인 → 추가 → 커밋 → 푸시 (비트버킷)
git status && git add . && git commit -m "메시지" && git push bitbucket main

# 상태 확인 → 추가 → 커밋 → 푸시 (깃허브)
git status && git add . && git commit -m "메시지" && git push github main

# 양쪽 모두 푸시
git add . && git commit -m "메시지" && git push bitbucket main && git push github main
```

---

## 추가 리소스

- [Bitbucket Git 튜토리얼](https://www.atlassian.com/git/tutorials)
- [GitHub Git 가이드](https://docs.github.com/en/get-started)
- [Git 공식 문서](https://git-scm.com/doc)
