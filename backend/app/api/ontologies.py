from fastapi import APIRouter, HTTPException, Depends
from typing import List
from sqlalchemy.orm import Session
from app.models import (
    Ontology, OntologyCreate, OntologyUpdate
)
from app.database import get_db, OntologyDB
from datetime import datetime

router = APIRouter()

def db_to_ontology(db_ontology: OntologyDB) -> Ontology:
    """DB 모델을 Pydantic 모델로 변환"""
    return Ontology(
        id=db_ontology.id,
        name=db_ontology.name,
        description=db_ontology.description,
        created_at=db_ontology.created_at
    )

@router.get("/", response_model=List[Ontology])
async def get_ontologies(db: Session = Depends(get_db)):
    """모든 온톨로지 조회"""
    ontologies = db.query(OntologyDB).order_by(OntologyDB.created_at.desc()).all()
    return [db_to_ontology(ont) for ont in ontologies]

@router.get("/{ontology_id}", response_model=Ontology)
async def get_ontology(ontology_id: int, db: Session = Depends(get_db)):
    """특정 온톨로지 조회"""
    ontology = db.query(OntologyDB).filter(OntologyDB.id == ontology_id).first()
    if not ontology:
        raise HTTPException(status_code=404, detail="Ontology not found")
    return db_to_ontology(ontology)

@router.post("/", response_model=Ontology)
async def create_ontology(ontology: OntologyCreate, db: Session = Depends(get_db)):
    """새 온톨로지 생성"""
    db_ontology = OntologyDB(
        name=ontology.name,
        description=ontology.description,
        created_at=datetime.now()
    )
    db.add(db_ontology)
    db.commit()
    db.refresh(db_ontology)
    return db_to_ontology(db_ontology)

@router.put("/{ontology_id}", response_model=Ontology)
async def update_ontology(
    ontology_id: int, 
    ontology_update: OntologyUpdate,
    db: Session = Depends(get_db)
):
    """온톨로지 수정"""
    db_ontology = db.query(OntologyDB).filter(OntologyDB.id == ontology_id).first()
    if not db_ontology:
        raise HTTPException(status_code=404, detail="Ontology not found")
    
    if ontology_update.name:
        db_ontology.name = ontology_update.name
    if ontology_update.description is not None:
        db_ontology.description = ontology_update.description
    
    db.commit()
    db.refresh(db_ontology)
    return db_to_ontology(db_ontology)

@router.delete("/{ontology_id}")
async def delete_ontology(ontology_id: int, db: Session = Depends(get_db)):
    """온톨로지 삭제 (관련 카테고리도 함께 삭제)"""
    db_ontology = db.query(OntologyDB).filter(OntologyDB.id == ontology_id).first()
    if not db_ontology:
        raise HTTPException(status_code=404, detail="Ontology not found")
    
    # 관련 카테고리도 삭제
    from app.database import CategoryDB
    db.query(CategoryDB).filter(CategoryDB.ontology_id == ontology_id).delete()
    
    db.delete(db_ontology)
    db.commit()
    return {"message": "Ontology deleted successfully"}
