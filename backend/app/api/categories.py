from fastapi import APIRouter, HTTPException, Depends
from typing import List
from sqlalchemy.orm import Session
from app.models import (
    Category, CategoryCreate, CategoryUpdate,
    DescriptionGenerateRequest, DescriptionGenerateResponse,
    ExampleGenerateRequest, ExampleGenerateResponse,
    CategoryReviewRequest, CategoryReviewResponse,
    AllCategoriesReviewRequest, AllCategoriesReviewResponse
)
from app.services.llm_service import get_llm_service
from app.database import get_db, CategoryDB, OntologyDB
from datetime import datetime

router = APIRouter()
llm_service = get_llm_service()

def db_to_category(db_category: CategoryDB) -> Category:
    """DB 모델을 Pydantic 모델로 변환"""
    return Category(
        id=db_category.id,
        ontology_id=db_category.ontology_id,
        name=db_category.name,
        description=db_category.description,
        examples=db_category.examples if db_category.examples else [],
        created_at=db_category.created_at
    )

@router.get("/all", response_model=List[Category])
async def get_all_categories(db: Session = Depends(get_db)):
    """모든 카테고리 조회 (분류용)"""
    categories = db.query(CategoryDB).order_by(CategoryDB.created_at.desc()).all()
    return [db_to_category(cat) for cat in categories]

@router.get("/ontology/{ontology_id}", response_model=List[Category])
async def get_categories_by_ontology(ontology_id: int, db: Session = Depends(get_db)):
    """특정 온톨로지의 모든 카테고리 조회"""
    try:
        # 온톨로지 존재 확인
        ontology = db.query(OntologyDB).filter(OntologyDB.id == ontology_id).first()
        if not ontology:
            raise HTTPException(status_code=404, detail=f"Ontology with id {ontology_id} not found")
        
        categories = db.query(CategoryDB).filter(CategoryDB.ontology_id == ontology_id).order_by(CategoryDB.created_at.desc()).all()
        return [db_to_category(cat) for cat in categories]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"카테고리 조회 중 오류 발생: {str(e)}")

@router.get("/{category_id}", response_model=Category)
async def get_category(category_id: int, db: Session = Depends(get_db)):
    """특정 카테고리 조회"""
    category = db.query(CategoryDB).filter(CategoryDB.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return db_to_category(category)

@router.post("/", response_model=Category)
async def create_category(category: CategoryCreate, db: Session = Depends(get_db)):
    """새 카테고리 생성"""
    # 온톨로지 존재 확인
    ontology = db.query(OntologyDB).filter(OntologyDB.id == category.ontology_id).first()
    if not ontology:
        raise HTTPException(status_code=404, detail="Ontology not found")
    
    # 같은 온톨로지 내에서 중복 이름 체크
    existing_category = db.query(CategoryDB).filter(
        CategoryDB.ontology_id == category.ontology_id,
        CategoryDB.name == category.name.strip()
    ).first()
    if existing_category:
        raise HTTPException(status_code=400, detail=f"카테고리 '{category.name}'가 이미 존재합니다.")
    
    db_category = CategoryDB(
        ontology_id=category.ontology_id,
        name=category.name.strip(),
        description=category.description,
        examples=category.examples if category.examples else [],
        created_at=datetime.now()
    )
    db.add(db_category)
    db.commit()
    db.refresh(db_category)
    return db_to_category(db_category)

@router.put("/{category_id}", response_model=Category)
async def update_category(
    category_id: int, 
    category_update: CategoryUpdate,
    db: Session = Depends(get_db)
):
    """카테고리 수정"""
    db_category = db.query(CategoryDB).filter(CategoryDB.id == category_id).first()
    if not db_category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    if category_update.name:
        db_category.name = category_update.name
    if category_update.description is not None:
        db_category.description = category_update.description
    if category_update.examples is not None:
        db_category.examples = category_update.examples
    
    db.commit()
    db.refresh(db_category)
    return db_to_category(db_category)

@router.delete("/{category_id}")
async def delete_category(category_id: int, db: Session = Depends(get_db)):
    """카테고리 삭제"""
    db_category = db.query(CategoryDB).filter(CategoryDB.id == category_id).first()
    if not db_category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    db.delete(db_category)
    db.commit()
    return {"message": "Category deleted successfully"}

@router.post("/generate-description", response_model=DescriptionGenerateResponse)
async def generate_description(
    request: DescriptionGenerateRequest,
    db: Session = Depends(get_db)
):
    """카테고리명에 대한 자동 설명 생성 (기존 설명이 있으면 개선/보완, DB에 저장된 예시를 few-shot examples로 활용)"""
    try:
        # DB에서 설명과 예시가 있는 다른 카테고리들을 가져와서 few-shot examples로 활용
        similar_categories = db.query(CategoryDB).filter(
            CategoryDB.name != request.category_name,
            CategoryDB.description.isnot(None),
            CategoryDB.examples.isnot(None)
        ).limit(3).all()
        
        # CategoryDB를 Category로 변환
        example_categories = []
        for cat_db in similar_categories:
            if cat_db.examples and len(cat_db.examples) > 0:
                example_categories.append(db_to_category(cat_db))
        
        description = await llm_service.generate_description(
            request.category_name,
            existing_description=request.existing_description,
            examples=example_categories if example_categories else None
        )
        return DescriptionGenerateResponse(description=description)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/generate-examples", response_model=ExampleGenerateResponse)
async def generate_examples(
    request: ExampleGenerateRequest,
    db: Session = Depends(get_db)
):
    """카테고리에 대한 예시 문의 생성 (기존 예시가 있으면 참고하여 생성)"""
    try:
        examples = await llm_service.generate_examples(
            request.category_name,
            request.description,
            existing_examples=request.existing_examples
        )
        return ExampleGenerateResponse(examples=examples)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/review", response_model=CategoryReviewResponse)
async def review_category(
    request: CategoryReviewRequest,
    db: Session = Depends(get_db)
):
    """카테고리의 분류 품질을 검토하고 개선 제안을 제공"""
    try:
        # 카테고리 정보 가져오기
        if request.category_id:
            db_category = db.query(CategoryDB).filter(CategoryDB.id == request.category_id).first()
            if not db_category:
                raise HTTPException(status_code=404, detail="Category not found")
            category = db_to_category(db_category)
        else:
            category = request.category
        
        # 모든 카테고리 가져오기 (비교용) - 같은 온톨로지 내의 카테고리만
        if request.category_id:
            ontology_id = db_category.ontology_id
        else:
            ontology_id = category.ontology_id
        
        all_categories_db = db.query(CategoryDB).filter(CategoryDB.ontology_id == ontology_id).all()
        all_categories = [db_to_category(cat) for cat in all_categories_db]
        
        # 검토 수행
        review_result = await llm_service.review_category(category, all_categories)
        
        # 응답 구성
        suggestions = []
        for suggestion in review_result.get("suggestions", []):
            suggestions.append({
                "type": suggestion.get("type", "general"),
                "priority": suggestion.get("priority", "medium"),
                "message": suggestion.get("message", ""),
                "recommendation": suggestion.get("recommendation")
            })
        
        return CategoryReviewResponse(
            category_id=category.id,
            category_name=category.name,
            overall_score=review_result.get("overall_score", 0.5),
            suggestions=suggestions,
            summary=review_result.get("summary", "검토 완료")
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"카테고리 검토 중 오류 발생: {str(e)}")

@router.post("/review-all", response_model=AllCategoriesReviewResponse)
async def review_all_categories(
    request: AllCategoriesReviewRequest,
    db: Session = Depends(get_db)
):
    """온톨로지의 모든 카테고리를 전체적으로 검토"""
    try:
        # 온톨로지 존재 확인
        ontology = db.query(OntologyDB).filter(OntologyDB.id == request.ontology_id).first()
        if not ontology:
            raise HTTPException(status_code=404, detail="Ontology not found")
        
        # 검토 수행
        review_result = await llm_service.review_all_categories(request.categories)
        
        # 응답 구성
        suggestions = []
        for suggestion in review_result.get("suggestions", []):
            suggestions.append({
                "type": suggestion.get("type", "general"),
                "priority": suggestion.get("priority", "medium"),
                "message": suggestion.get("message", ""),
                "recommendation": suggestion.get("recommendation")
            })
        
        return AllCategoriesReviewResponse(
            ontology_id=request.ontology_id,
            overall_score=review_result.get("overall_score", 0.5),
            suggestions=suggestions,
            summary=review_result.get("summary", "전체 검토 완료"),
            category_scores=review_result.get("category_scores", {})
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"전체 카테고리 검토 중 오류 발생: {str(e)}")
