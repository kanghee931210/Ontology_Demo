#!/bin/bash

# 빠른 커밋 및 푸시 스크립트
# 사용법: ./quick-commit.sh "커밋 메시지"

if [ -z "$1" ]; then
    echo "사용법: ./quick-commit.sh \"커밋 메시지\""
    exit 1
fi

COMMIT_MESSAGE="$1"

echo "📝 변경사항 확인 중..."
git status

echo ""
read -p "계속하시겠습니까? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    exit 1
fi

echo "📦 파일 추가 중..."
git add .

echo "💾 커밋 중..."
git commit -m "$COMMIT_MESSAGE"

echo ""
read -p "비트버킷에 푸시하시겠습니까? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🚀 비트버킷에 푸시 중..."
    git push bitbucket main || git push bitbucket master
fi

echo ""
read -p "깃허브에 푸시하시겠습니까? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🚀 깃허브에 푸시 중..."
    git push github main || git push github master
fi

echo "✅ 완료!"
