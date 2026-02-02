from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import datetime

from app.models import (
    OntologyEdge, OntologyEdgeCreate, OntologyEdgeUpdate,
    TableMapping, TableMappingCreate,
    InsightReport, InsightTraceRequest, InsightTraceResponse,
    GraphNode, GraphLink, GraphData, Category,
    OntologyAnchor, OntologyAnchorCreate,
    CrossOntologyEdge, CrossOntologyEdgeCreate,
    AIDiplomatRequest, AIDiplomatSuggestion, AIDiplomatResponse,
    OntologyCluster, ClusterLink, WorldMapData
)
from app.database import (
    get_db, OntologyEdgeDB, TableMappingDB, InsightReportDB,
    CategoryDB, OntologyDB, DataRowDB,
    OntologyAnchorDB, CrossOntologyEdgeDB
)
from app.services.llm_service import get_llm_service

router = APIRouter()

# --- 그래프 데이터 API ---

@router.get("/graph", response_model=GraphData)
async def get_knowledge_graph(
    ontology_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """
    온톨로지 지식 그래프 데이터 반환
    - 노드: 카테고리 (데이터 양에 따라 크기 조절)
    - 링크: 카테고리 간 관계 (Edge)
    """
    nodes = []
    links = []
    
    # 1. 카테고리 노드 생성
    if ontology_id:
        categories = db.query(CategoryDB).filter(CategoryDB.ontology_id == ontology_id).all()
    else:
        categories = db.query(CategoryDB).all()
    
    for cat in categories:
        # 해당 카테고리로 분류된 데이터 수 (data_rows에서 분류_결과 컬럼 조회)
        # 실제 프로덕션에서는 더 효율적인 쿼리 필요
        data_count = 0
        
        nodes.append(GraphNode(
            id=cat.id,
            label=cat.name,
            group=cat.ontology_id,
            size=20 + (data_count * 0.5),  # 기본 20, 데이터가 많으면 커짐
            type="category",
            description=cat.description,
            data_count=data_count
        ))
    
    # 2. 엣지(관계) 링크 생성
    if ontology_id:
        # 특정 온톨로지의 카테고리 ID 목록
        cat_ids = [cat.id for cat in categories]
        edges = db.query(OntologyEdgeDB).filter(
            OntologyEdgeDB.source_category_id.in_(cat_ids) |
            OntologyEdgeDB.target_category_id.in_(cat_ids)
        ).all()
    else:
        edges = db.query(OntologyEdgeDB).all()
    
    for edge in edges:
        links.append(GraphLink(
            source=edge.source_category_id,
            target=edge.target_category_id,
            label=edge.relation_type,
            width=edge.weight * 3,  # 가중치에 따라 선 두께
            description=edge.description
        ))
    
    return GraphData(nodes=nodes, links=links)

@router.get("/graph/ontology/{ontology_id}", response_model=GraphData)
async def get_ontology_graph(ontology_id: int, db: Session = Depends(get_db)):
    """특정 온톨로지의 그래프 데이터만 반환"""
    return await get_knowledge_graph(ontology_id=ontology_id, db=db)


# --- 엣지(관계) CRUD API ---

@router.get("/edges", response_model=List[OntologyEdge])
async def get_edges(
    ontology_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """모든 엣지(관계) 조회"""
    if ontology_id:
        # 해당 온톨로지의 카테고리 ID 목록
        cat_ids = [c.id for c in db.query(CategoryDB).filter(CategoryDB.ontology_id == ontology_id).all()]
        edges = db.query(OntologyEdgeDB).filter(
            OntologyEdgeDB.source_category_id.in_(cat_ids) |
            OntologyEdgeDB.target_category_id.in_(cat_ids)
        ).all()
    else:
        edges = db.query(OntologyEdgeDB).all()
    
    return [
        OntologyEdge(
            id=e.id,
            source_category_id=e.source_category_id,
            target_category_id=e.target_category_id,
            relation_type=e.relation_type,
            weight=e.weight,
            description=e.description,
            created_at=e.created_at
        )
        for e in edges
    ]

@router.post("/edges", response_model=OntologyEdge)
async def create_edge(edge: OntologyEdgeCreate, db: Session = Depends(get_db)):
    """새로운 엣지(관계) 생성"""
    # 소스/타겟 카테고리 존재 확인
    source_cat = db.query(CategoryDB).filter(CategoryDB.id == edge.source_category_id).first()
    target_cat = db.query(CategoryDB).filter(CategoryDB.id == edge.target_category_id).first()
    
    if not source_cat or not target_cat:
        raise HTTPException(status_code=404, detail="소스 또는 타겟 카테고리를 찾을 수 없습니다.")
    
    # 중복 체크
    existing = db.query(OntologyEdgeDB).filter(
        OntologyEdgeDB.source_category_id == edge.source_category_id,
        OntologyEdgeDB.target_category_id == edge.target_category_id
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="이미 동일한 관계가 존재합니다.")
    
    db_edge = OntologyEdgeDB(
        source_category_id=edge.source_category_id,
        target_category_id=edge.target_category_id,
        relation_type=edge.relation_type,
        weight=edge.weight,
        description=edge.description,
        created_at=datetime.now()
    )
    db.add(db_edge)
    db.commit()
    db.refresh(db_edge)
    
    return OntologyEdge(
        id=db_edge.id,
        source_category_id=db_edge.source_category_id,
        target_category_id=db_edge.target_category_id,
        relation_type=db_edge.relation_type,
        weight=db_edge.weight,
        description=db_edge.description,
        created_at=db_edge.created_at
    )

@router.put("/edges/{edge_id}", response_model=OntologyEdge)
async def update_edge(edge_id: int, edge: OntologyEdgeUpdate, db: Session = Depends(get_db)):
    """엣지(관계) 수정"""
    db_edge = db.query(OntologyEdgeDB).filter(OntologyEdgeDB.id == edge_id).first()
    if not db_edge:
        raise HTTPException(status_code=404, detail="엣지를 찾을 수 없습니다.")
    
    if edge.relation_type is not None:
        db_edge.relation_type = edge.relation_type
    if edge.weight is not None:
        db_edge.weight = edge.weight
    if edge.description is not None:
        db_edge.description = edge.description
    
    db.commit()
    db.refresh(db_edge)
    
    return OntologyEdge(
        id=db_edge.id,
        source_category_id=db_edge.source_category_id,
        target_category_id=db_edge.target_category_id,
        relation_type=db_edge.relation_type,
        weight=db_edge.weight,
        description=db_edge.description,
        created_at=db_edge.created_at
    )

@router.delete("/edges/{edge_id}")
async def delete_edge(edge_id: int, db: Session = Depends(get_db)):
    """엣지(관계) 삭제"""
    db_edge = db.query(OntologyEdgeDB).filter(OntologyEdgeDB.id == edge_id).first()
    if not db_edge:
        raise HTTPException(status_code=404, detail="엣지를 찾을 수 없습니다.")
    
    db.delete(db_edge)
    db.commit()
    
    return {"message": "관계가 삭제되었습니다."}


# --- 인사이트 추적 API ---

@router.post("/trace", response_model=InsightTraceResponse)
async def trace_insight(request: InsightTraceRequest, db: Session = Depends(get_db)):
    """
    AI Key 기능: 특정 카테고리를 중심으로 연결된 관계를 추적하고 인사이트 생성
    """
    # 대상 카테고리 조회
    target_cat = db.query(CategoryDB).filter(CategoryDB.id == request.target_category_id).first()
    if not target_cat:
        raise HTTPException(status_code=404, detail="카테고리를 찾을 수 없습니다.")
    
    # 연결된 엣지 조회 (인바운드 + 아웃바운드)
    inbound_edges = db.query(OntologyEdgeDB).filter(
        OntologyEdgeDB.target_category_id == request.target_category_id
    ).all()
    
    outbound_edges = db.query(OntologyEdgeDB).filter(
        OntologyEdgeDB.source_category_id == request.target_category_id
    ).all()
    
    # 추적 경로 구성
    trace_path = []
    related_categories = []
    
    # 인바운드 (원인이 되는 카테고리들)
    for edge in inbound_edges:
        source_cat = db.query(CategoryDB).filter(CategoryDB.id == edge.source_category_id).first()
        if source_cat:
            trace_path.append({
                "node_id": source_cat.id,
                "name": source_cat.name,
                "direction": "inbound",
                "relation": edge.relation_type,
                "weight": edge.weight
            })
            related_categories.append(f"{source_cat.name} → {edge.relation_type}")
    
    # 아웃바운드 (영향을 받는 카테고리들)
    for edge in outbound_edges:
        target_cat_related = db.query(CategoryDB).filter(CategoryDB.id == edge.target_category_id).first()
        if target_cat_related:
            trace_path.append({
                "node_id": target_cat_related.id,
                "name": target_cat_related.name,
                "direction": "outbound",
                "relation": edge.relation_type,
                "weight": edge.weight
            })
            related_categories.append(f"{edge.relation_type} → {target_cat_related.name}")
    
    # LLM으로 인사이트 요약 생성
    llm_service = get_llm_service()
    
    if trace_path:
        # 관계 정보를 프롬프트로 구성
        inbound_info = [p for p in trace_path if p["direction"] == "inbound"]
        outbound_info = [p for p in trace_path if p["direction"] == "outbound"]
        
        prompt_context = f"""
분석 대상 카테고리: {target_cat.name}
{f'설명: {target_cat.description}' if target_cat.description else ''}

원인 카테고리 (이 카테고리에 영향을 주는):
{chr(10).join([f"- {p['name']} ({p['relation']})" for p in inbound_info]) if inbound_info else "- 없음"}

결과 카테고리 (이 카테고리가 영향을 주는):
{chr(10).join([f"- {p['name']} ({p['relation']})" for p in outbound_info]) if outbound_info else "- 없음"}
"""
        
        try:
            # 간단한 분석 요약 생성
            from langchain_core.prompts import ChatPromptTemplate
            
            llm = llm_service._get_llm()
            prompt = ChatPromptTemplate.from_messages([
                ("system", """당신은 데이터 분석 전문가입니다. 
주어진 카테고리와 연결된 관계를 분석하여 비즈니스 인사이트를 도출해주세요.
답변은 2-3문장으로 간결하게 작성하세요."""),
                ("human", prompt_context)
            ])
            
            chain = prompt | llm
            response = await chain.ainvoke({})
            summary = response.content.strip()
        except Exception as e:
            summary = f"'{target_cat.name}' 카테고리는 {len(inbound_info)}개의 원인 카테고리와 {len(outbound_info)}개의 결과 카테고리와 연결되어 있습니다."
    else:
        summary = f"'{target_cat.name}' 카테고리는 아직 다른 카테고리와 연결되어 있지 않습니다. 관계를 추가해보세요."
    
    # 인사이트 리포트 저장
    db_report = InsightReportDB(
        ontology_id=request.ontology_id,
        target_category_id=request.target_category_id,
        summary=summary,
        trace_path=trace_path,
        created_at=datetime.now()
    )
    db.add(db_report)
    db.commit()
    db.refresh(db_report)
    
    return InsightTraceResponse(
        summary=summary,
        trace_path=trace_path,
        related_categories=related_categories,
        insight_id=db_report.id
    )


# --- 인사이트 리포트(항해일지) API ---

@router.get("/reports", response_model=List[InsightReport])
async def get_reports(
    ontology_id: Optional[int] = None,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """인사이트 리포트 목록 조회"""
    query = db.query(InsightReportDB)
    
    if ontology_id:
        query = query.filter(InsightReportDB.ontology_id == ontology_id)
    
    reports = query.order_by(InsightReportDB.created_at.desc()).limit(limit).all()
    
    return [
        InsightReport(
            id=r.id,
            ontology_id=r.ontology_id,
            target_category_id=r.target_category_id,
            summary=r.summary,
            trace_path=r.trace_path,
            created_at=r.created_at
        )
        for r in reports
    ]

@router.delete("/reports/{report_id}")
async def delete_report(report_id: int, db: Session = Depends(get_db)):
    """인사이트 리포트 삭제"""
    report = db.query(InsightReportDB).filter(InsightReportDB.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="리포트를 찾을 수 없습니다.")
    
    db.delete(report)
    db.commit()
    
    return {"message": "리포트가 삭제되었습니다."}


# --- AI 자동 관계 생성 API ---

@router.post("/auto-edge")
async def auto_generate_edge(
    ontology_id: int,
    db: Session = Depends(get_db)
):
    """
    AI가 온톨로지 내 카테고리들의 관계를 자동으로 분석하고 생성
    """
    categories = db.query(CategoryDB).filter(CategoryDB.ontology_id == ontology_id).all()
    
    if len(categories) < 2:
        raise HTTPException(status_code=400, detail="관계를 생성하려면 최소 2개의 카테고리가 필요합니다.")
    
    llm_service = get_llm_service()
    
    # 카테고리 정보 구성
    cat_info = "\n".join([
        f"- ID: {cat.id}, 이름: {cat.name}" + (f", 설명: {cat.description}" if cat.description else "")
        for cat in categories
    ])
    
    try:
        from langchain_core.prompts import ChatPromptTemplate
        import json
        
        llm = llm_service._get_llm()
        
        # 시스템 메시지와 휴먼 메시지를 직접 구성
        system_message = """당신은 카테고리 간의 인과관계를 분석하는 전문가입니다.
주어진 카테고리 목록을 분석하여 의미 있는 관계를 찾아주세요.

관계 유형:
- causes: A가 B의 원인이 됨
- leads_to: A가 B로 이어짐
- relates_to: A와 B가 관련됨
- prevents: A가 B를 방지함

반드시 다음 JSON 형식으로만 답변하세요:
[
  {{"source_id": 1, "target_id": 2, "relation": "causes", "description": "관계 설명"}}
]

관계가 없으면 빈 배열 []을 반환하세요."""
        
        human_message = f"다음 카테고리들의 관계를 분석해주세요:\n\n{cat_info}"
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_message),
            ("human", "{input}")
        ])
        
        chain = prompt | llm
        response = await chain.ainvoke({"input": human_message})
        content = response.content.strip()
        
        # JSON 파싱
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        
        relations = json.loads(content)
        
        created_edges = []
        for rel in relations:
            # 이미 존재하는 관계인지 확인
            existing = db.query(OntologyEdgeDB).filter(
                OntologyEdgeDB.source_category_id == rel["source_id"],
                OntologyEdgeDB.target_category_id == rel["target_id"]
            ).first()
            
            if not existing:
                db_edge = OntologyEdgeDB(
                    source_category_id=rel["source_id"],
                    target_category_id=rel["target_id"],
                    relation_type=rel.get("relation", "relates_to"),
                    weight=0.8,
                    description=rel.get("description", ""),
                    created_at=datetime.now()
                )
                db.add(db_edge)
                created_edges.append({
                    "source_id": rel["source_id"],
                    "target_id": rel["target_id"],
                    "relation": rel.get("relation", "relates_to")
                })
        
        db.commit()
        
        return {
            "message": f"{len(created_edges)}개의 새로운 관계가 생성되었습니다.",
            "created_edges": created_edges
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"관계 생성 중 오류: {str(e)}")


# --- 관계 유형 목록 ---

RELATION_TYPES = [
    {"value": "causes", "label": "원인이 됨 (causes)", "description": "A가 B의 원인"},
    {"value": "leads_to", "label": "이어짐 (leads_to)", "description": "A가 B로 이어짐"},
    {"value": "relates_to", "label": "관련됨 (relates_to)", "description": "A와 B가 관련"},
    {"value": "prevents", "label": "방지함 (prevents)", "description": "A가 B를 방지"},
    {"value": "includes", "label": "포함함 (includes)", "description": "A가 B를 포함"},
    {"value": "depends_on", "label": "의존함 (depends_on)", "description": "A가 B에 의존"},
]

@router.get("/relation-types")
async def get_relation_types():
    """사용 가능한 관계 유형 목록"""
    return {"relation_types": RELATION_TYPES}


# =============================================================================
# [Archipelago] 온톨로지 간 연결 API
# =============================================================================

# --- World Map (광역 지도) API ---

@router.get("/world-map", response_model=WorldMapData)
async def get_world_map(db: Session = Depends(get_db)):
    """
    온톨로지 클러스터 간의 연결을 보여주는 광역 지도 데이터
    - 온톨로지의 제목과 설명을 기반으로 의미적 관계 표시
    """
    # 1. 온톨로지 클러스터 생성
    ontologies = db.query(OntologyDB).all()
    clusters = []
    
    for ont in ontologies:
        cat_count = db.query(CategoryDB).filter(CategoryDB.ontology_id == ont.id).count()
        clusters.append(OntologyCluster(
            id=ont.id,
            name=ont.name,
            description=ont.description or "",
            category_count=cat_count,
            size=50 + (cat_count * 8)  # 카테고리 수에 비례 (기본 크기 증가)
        ))
    
    # 2. 온톨로지 간 의미적 관계 링크 (저장된 관계 기반)
    links = []
    
    # OntologyRelationDB에서 관계 조회 (새로운 테이블)
    from app.database import OntologyRelationDB
    relations = db.query(OntologyRelationDB).all()
    
    for rel in relations:
        links.append(ClusterLink(
            source_ontology_id=rel.ontology_id_1,
            target_ontology_id=rel.ontology_id_2,
            relation_type=rel.relation_type,
            similarity=rel.similarity,
            description=rel.description,
            width=max(2, rel.similarity * 10)  # 유사도에 따른 선 두께
        ))
    
    return WorldMapData(clusters=clusters, links=links)


@router.post("/world-map/analyze-relations")
async def analyze_ontology_relations(db: Session = Depends(get_db)):
    """
    AI를 사용하여 온톨로지 간의 의미적 관계를 분석하고 저장
    """
    from app.database import OntologyRelationDB
    
    ontologies = db.query(OntologyDB).all()
    
    if len(ontologies) < 2:
        return {"message": "분석할 온톨로지가 2개 이상 필요합니다.", "relations": []}
    
    # 기존 관계 삭제
    db.query(OntologyRelationDB).delete()
    db.commit()
    
    llm_service = get_llm_service()
    relations = []
    
    # 모든 온톨로지 쌍에 대해 관계 분석
    for i, ont1 in enumerate(ontologies):
        for ont2 in ontologies[i+1:]:
            prompt = f"""두 온톨로지(분류 체계)의 관계를 분석해주세요.

## 온톨로지 A
- 이름: {ont1.name}
- 설명: {ont1.description or '설명 없음'}

## 온톨로지 B
- 이름: {ont2.name}
- 설명: {ont2.description or '설명 없음'}

## 분석 요청
1. 두 온톨로지가 의미적으로 얼마나 관련되어 있는지 0~1 사이 점수로 평가
2. 관계 유형 선택: related_to(관련됨), complements(보완), overlaps(중복), depends_on(의존), independent(독립)
3. 관계 설명 (한 문장)

## 응답 형식 (JSON만 출력)
{{"similarity": 0.7, "relation_type": "related_to", "description": "두 온톨로지는 서로 보완적인 관계입니다."}}
"""
            try:
                response = await llm_service.generate_response(prompt)
                
                import json
                import re
                json_match = re.search(r'\{[^}]+\}', response)
                if json_match:
                    result = json.loads(json_match.group())
                    similarity = float(result.get('similarity', 0))
                    
                    # 유사도가 0.2 이상인 경우만 저장
                    if similarity >= 0.2:
                        relation = OntologyRelationDB(
                            ontology_id_1=ont1.id,
                            ontology_id_2=ont2.id,
                            relation_type=result.get('relation_type', 'related_to'),
                            similarity=similarity,
                            description=result.get('description', '')
                        )
                        db.add(relation)
                        relations.append({
                            "ontology_1": ont1.name,
                            "ontology_2": ont2.name,
                            "relation_type": result.get('relation_type'),
                            "similarity": similarity,
                            "description": result.get('description')
                        })
            except Exception as e:
                print(f"관계 분석 오류 ({ont1.name} - {ont2.name}): {e}")
                continue
    
    db.commit()
    
    return {
        "message": f"{len(relations)}개의 온톨로지 관계가 분석되었습니다.",
        "relations": relations
    }


# --- Cross-Ontology Edge (Bridge) API ---

@router.get("/cross-edges", response_model=List[CrossOntologyEdge])
async def get_cross_edges(
    ontology_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """크로스 온톨로지 엣지 목록"""
    query = db.query(CrossOntologyEdgeDB)
    
    if ontology_id:
        query = query.filter(
            (CrossOntologyEdgeDB.source_ontology_id == ontology_id) |
            (CrossOntologyEdgeDB.target_ontology_id == ontology_id)
        )
    
    edges = query.all()
    return [
        CrossOntologyEdge(
            id=e.id,
            source_ontology_id=e.source_ontology_id,
            source_category_id=e.source_category_id,
            target_ontology_id=e.target_ontology_id,
            target_category_id=e.target_category_id,
            relation_type=e.relation_type,
            weight=e.weight,
            description=e.description,
            ai_suggested=e.ai_suggested,
            approved=e.approved,
            created_at=e.created_at
        )
        for e in edges
    ]

@router.post("/cross-edges", response_model=CrossOntologyEdge)
async def create_cross_edge(edge: CrossOntologyEdgeCreate, db: Session = Depends(get_db)):
    """크로스 온톨로지 엣지 생성 (Bridge Builder)"""
    # 검증
    source_cat = db.query(CategoryDB).filter(CategoryDB.id == edge.source_category_id).first()
    target_cat = db.query(CategoryDB).filter(CategoryDB.id == edge.target_category_id).first()
    
    if not source_cat or not target_cat:
        raise HTTPException(status_code=404, detail="카테고리를 찾을 수 없습니다.")
    
    # 중복 체크
    existing = db.query(CrossOntologyEdgeDB).filter(
        CrossOntologyEdgeDB.source_category_id == edge.source_category_id,
        CrossOntologyEdgeDB.target_category_id == edge.target_category_id
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="이미 동일한 연결이 존재합니다.")
    
    db_edge = CrossOntologyEdgeDB(
        source_ontology_id=edge.source_ontology_id,
        source_category_id=edge.source_category_id,
        target_ontology_id=edge.target_ontology_id,
        target_category_id=edge.target_category_id,
        relation_type=edge.relation_type,
        weight=edge.weight,
        description=edge.description,
        ai_suggested=0,
        approved=1,
        created_at=datetime.now()
    )
    db.add(db_edge)
    db.commit()
    db.refresh(db_edge)
    
    return CrossOntologyEdge(
        id=db_edge.id,
        source_ontology_id=db_edge.source_ontology_id,
        source_category_id=db_edge.source_category_id,
        target_ontology_id=db_edge.target_ontology_id,
        target_category_id=db_edge.target_category_id,
        relation_type=db_edge.relation_type,
        weight=db_edge.weight,
        description=db_edge.description,
        ai_suggested=db_edge.ai_suggested,
        approved=db_edge.approved,
        created_at=db_edge.created_at
    )

@router.delete("/cross-edges/{edge_id}")
async def delete_cross_edge(edge_id: int, db: Session = Depends(get_db)):
    """크로스 온톨로지 엣지 삭제"""
    edge = db.query(CrossOntologyEdgeDB).filter(CrossOntologyEdgeDB.id == edge_id).first()
    if not edge:
        raise HTTPException(status_code=404, detail="엣지를 찾을 수 없습니다.")
    
    db.delete(edge)
    db.commit()
    return {"message": "연결이 삭제되었습니다."}

@router.put("/cross-edges/{edge_id}/approve")
async def approve_cross_edge(edge_id: int, approved: bool, db: Session = Depends(get_db)):
    """AI 제안 엣지 승인/거절"""
    edge = db.query(CrossOntologyEdgeDB).filter(CrossOntologyEdgeDB.id == edge_id).first()
    if not edge:
        raise HTTPException(status_code=404, detail="엣지를 찾을 수 없습니다.")
    
    edge.approved = 1 if approved else 0
    db.commit()
    return {"message": "승인" if approved else "거절", "edge_id": edge_id}


# --- AI Diplomat (AI 외교관) API ---

@router.post("/ai-diplomat", response_model=AIDiplomatResponse)
async def ai_diplomat(request: AIDiplomatRequest, db: Session = Depends(get_db)):
    """
    두 온톨로지 간의 의미적 연결을 AI가 분석하여 제안
    """
    # 두 온톨로지의 카테고리 조회
    cats_1 = db.query(CategoryDB).filter(CategoryDB.ontology_id == request.ontology_id_1).all()
    cats_2 = db.query(CategoryDB).filter(CategoryDB.ontology_id == request.ontology_id_2).all()
    
    if not cats_1 or not cats_2:
        raise HTTPException(status_code=400, detail="두 온톨로지 모두 카테고리가 있어야 합니다.")
    
    ont_1 = db.query(OntologyDB).filter(OntologyDB.id == request.ontology_id_1).first()
    ont_2 = db.query(OntologyDB).filter(OntologyDB.id == request.ontology_id_2).first()
    
    # 카테고리 정보 구성
    list_1 = "\n".join([
        f"- ID: {c.id}, 이름: {c.name}" + (f", 설명: {c.description}" if c.description else "")
        for c in cats_1
    ])
    list_2 = "\n".join([
        f"- ID: {c.id}, 이름: {c.name}" + (f", 설명: {c.description}" if c.description else "")
        for c in cats_2
    ])
    
    llm_service = get_llm_service()
    
    try:
        from langchain_core.prompts import ChatPromptTemplate
        import json
        
        llm = llm_service._get_llm()
        
        system_message = """당신은 두 온톨로지 간의 의미적 연결을 분석하는 전문가입니다.
두 개의 카테고리 목록을 비교하여 의미상 연결될 수 있는 쌍을 찾아주세요.

관계 유형:
- same_as: 동일하거나 유사한 개념 (예: "상품 파손" = "물류 사고")
- causes: A가 B의 원인 (예: "배송지연" → "환불요청")
- leads_to: A가 B로 이어짐
- relates_to: 관련성 있음

반드시 다음 JSON 형식으로만 답변하세요:
[
  {{"source_id": 1, "target_id": 5, "relation": "causes", "confidence": 0.9, "reason": "배송 지연은 환불의 주요 원인"}}
]

확실한 연결만 제안하세요. 불확실하면 빈 배열 []을 반환하세요."""

        human_message = f"""온톨로지 A ({ont_1.name}):
{list_1}

온톨로지 B ({ont_2.name}):
{list_2}

두 온톨로지 간의 의미적 연결을 분석해주세요."""

        prompt = ChatPromptTemplate.from_messages([
            ("system", system_message),
            ("human", "{input}")
        ])
        
        chain = prompt | llm
        response = await chain.ainvoke({"input": human_message})
        content = response.content.strip()
        
        # JSON 파싱
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        
        suggestions_data = json.loads(content)
        
        # 카테고리 이름 매핑
        cat_name_map = {c.id: c.name for c in cats_1 + cats_2}
        
        suggestions = []
        for s in suggestions_data:
            source_id = s.get("source_id")
            target_id = s.get("target_id")
            
            # 소스가 어느 온톨로지인지 확인
            source_in_1 = any(c.id == source_id for c in cats_1)
            
            suggestions.append(AIDiplomatSuggestion(
                source_category_id=source_id,
                source_category_name=cat_name_map.get(source_id, "Unknown"),
                source_ontology_id=request.ontology_id_1 if source_in_1 else request.ontology_id_2,
                target_category_id=target_id,
                target_category_name=cat_name_map.get(target_id, "Unknown"),
                target_ontology_id=request.ontology_id_2 if source_in_1 else request.ontology_id_1,
                relation_type=s.get("relation", "relates_to"),
                confidence=s.get("confidence", 0.5),
                reason=s.get("reason", "")
            ))
            
            # DB에 AI 제안으로 저장 (미승인 상태)
            db_edge = CrossOntologyEdgeDB(
                source_ontology_id=request.ontology_id_1 if source_in_1 else request.ontology_id_2,
                source_category_id=source_id,
                target_ontology_id=request.ontology_id_2 if source_in_1 else request.ontology_id_1,
                target_category_id=target_id,
                relation_type=s.get("relation", "relates_to"),
                weight=s.get("confidence", 0.5),
                description=s.get("reason", ""),
                ai_suggested=1,
                approved=0,  # 미승인 상태로 저장
                created_at=datetime.now()
            )
            db.add(db_edge)
        
        db.commit()
        
        return AIDiplomatResponse(
            suggestions=suggestions,
            total_found=len(suggestions)
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI 분석 중 오류: {str(e)}")


# --- Common Anchor (공통 닻) API ---

@router.get("/anchors", response_model=List[OntologyAnchor])
async def get_anchors(db: Session = Depends(get_db)):
    """공통 닻(조인 키) 목록"""
    anchors = db.query(OntologyAnchorDB).all()
    return [
        OntologyAnchor(
            id=a.id,
            ontology_id_1=a.ontology_id_1,
            column_name_1=a.column_name_1,
            ontology_id_2=a.ontology_id_2,
            column_name_2=a.column_name_2,
            description=a.description,
            created_at=a.created_at
        )
        for a in anchors
    ]

@router.post("/anchors", response_model=OntologyAnchor)
async def create_anchor(anchor: OntologyAnchorCreate, db: Session = Depends(get_db)):
    """공통 닻 생성"""
    db_anchor = OntologyAnchorDB(
        ontology_id_1=anchor.ontology_id_1,
        column_name_1=anchor.column_name_1,
        ontology_id_2=anchor.ontology_id_2,
        column_name_2=anchor.column_name_2,
        description=anchor.description,
        created_at=datetime.now()
    )
    db.add(db_anchor)
    db.commit()
    db.refresh(db_anchor)
    
    return OntologyAnchor(
        id=db_anchor.id,
        ontology_id_1=db_anchor.ontology_id_1,
        column_name_1=db_anchor.column_name_1,
        ontology_id_2=db_anchor.ontology_id_2,
        column_name_2=db_anchor.column_name_2,
        description=db_anchor.description,
        created_at=db_anchor.created_at
    )

@router.delete("/anchors/{anchor_id}")
async def delete_anchor(anchor_id: int, db: Session = Depends(get_db)):
    """공통 닻 삭제"""
    anchor = db.query(OntologyAnchorDB).filter(OntologyAnchorDB.id == anchor_id).first()
    if not anchor:
        raise HTTPException(status_code=404, detail="앵커를 찾을 수 없습니다.")
    
    db.delete(anchor)
    db.commit()
    return {"message": "앵커가 삭제되었습니다."}


# --- Bridge View 용 통합 그래프 API ---

@router.get("/bridge-graph")
async def get_bridge_graph(
    ontology_id_1: int,
    ontology_id_2: int,
    db: Session = Depends(get_db)
):
    """
    두 온톨로지를 나란히 보여주는 Bridge Builder용 그래프 데이터
    """
    # 온톨로지 1 데이터
    ont_1 = db.query(OntologyDB).filter(OntologyDB.id == ontology_id_1).first()
    cats_1 = db.query(CategoryDB).filter(CategoryDB.ontology_id == ontology_id_1).all()
    
    # 온톨로지 2 데이터
    ont_2 = db.query(OntologyDB).filter(OntologyDB.id == ontology_id_2).first()
    cats_2 = db.query(CategoryDB).filter(CategoryDB.ontology_id == ontology_id_2).all()
    
    if not ont_1 or not ont_2:
        raise HTTPException(status_code=404, detail="온톨로지를 찾을 수 없습니다.")
    
    # 두 온톨로지 간의 기존 연결
    cross_edges = db.query(CrossOntologyEdgeDB).filter(
        ((CrossOntologyEdgeDB.source_ontology_id == ontology_id_1) & 
         (CrossOntologyEdgeDB.target_ontology_id == ontology_id_2)) |
        ((CrossOntologyEdgeDB.source_ontology_id == ontology_id_2) & 
         (CrossOntologyEdgeDB.target_ontology_id == ontology_id_1))
    ).all()
    
    return {
        "ontology_1": {
            "id": ont_1.id,
            "name": ont_1.name,
            "categories": [
                {"id": c.id, "name": c.name, "description": c.description}
                for c in cats_1
            ]
        },
        "ontology_2": {
            "id": ont_2.id,
            "name": ont_2.name,
            "categories": [
                {"id": c.id, "name": c.name, "description": c.description}
                for c in cats_2
            ]
        },
        "cross_edges": [
            {
                "id": e.id,
                "source_category_id": e.source_category_id,
                "target_category_id": e.target_category_id,
                "relation_type": e.relation_type,
                "ai_suggested": e.ai_suggested,
                "approved": e.approved
            }
            for e in cross_edges
        ]
    }


# 크로스 온톨로지 관계 유형
CROSS_RELATION_TYPES = [
    {"value": "same_as", "label": "동의어 (same_as)", "description": "동일하거나 유사한 개념"},
    {"value": "causes", "label": "원인이 됨 (causes)", "description": "A가 B의 원인"},
    {"value": "leads_to", "label": "이어짐 (leads_to)", "description": "A가 B로 이어짐"},
    {"value": "relates_to", "label": "관련됨 (relates_to)", "description": "A와 B가 관련"},
    {"value": "prevents", "label": "방지함 (prevents)", "description": "A가 B를 방지"},
]

@router.get("/cross-relation-types")
async def get_cross_relation_types():
    """크로스 온톨로지 관계 유형 목록"""
    return {"relation_types": CROSS_RELATION_TYPES}
