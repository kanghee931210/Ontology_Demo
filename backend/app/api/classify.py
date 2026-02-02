from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.models import ClassificationRequest, ClassificationResponse
from app.services.llm_service import get_llm_service
from app.database import get_db, ClassificationResultDB
from datetime import datetime

router = APIRouter()
llm_service = get_llm_service()

@router.post("/", response_model=ClassificationResponse)
async def classify_cs_data(
    request: ClassificationRequest,
    db: Session = Depends(get_db)
):
    """
    CS 데이터를 정의된 카테고리로 분류합니다. (LangChain Agent 사용)
    분류 결과와 점수(0~100)를 데이터베이스에 저장합니다.
    """
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")
    
    if not request.categories:
        raise HTTPException(status_code=400, detail="At least one category is required")
    
    try:
        result = await llm_service.classify_text(request.text, request.categories)
        
        # 분류 결과를 데이터베이스에 저장
        classification_result = ClassificationResultDB(
            text=request.text,
            category_name=result["category"],
            confidence_score=result.get("confidence_score", 50),
            reasoning=None,
            created_at=datetime.now()
        )
        db.add(classification_result)
        db.commit()
        db.refresh(classification_result)
        
        return ClassificationResponse(
            category=result["category"],
            confidence=result.get("confidence"),
            confidence_score=result.get("confidence_score"),
            reasoning=None
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
