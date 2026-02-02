from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, case
from datetime import datetime, timedelta
from typing import List
from app.models import APIUsageLog, APIUsageStats, APIUsageResponse
from app.database import get_db, APIUsageLogDB

router = APIRouter()

def db_to_usage_log(db_log: APIUsageLogDB) -> APIUsageLog:
    return APIUsageLog(
        id=db_log.id,
        model_type=db_log.model_type,
        model_name=db_log.model_name,
        operation=db_log.operation,
        input_tokens=db_log.input_tokens,
        output_tokens=db_log.output_tokens,
        estimated_cost=db_log.estimated_cost,
        success=db_log.success,
        error_message=db_log.error_message,
        created_at=db_log.created_at
    )

@router.get("/stats", response_model=APIUsageResponse)
async def get_usage_stats(days: int = 30, db: Session = Depends(get_db)):
    """API 사용량 통계 조회"""
    # 기간 설정
    start_date = datetime.now() - timedelta(days=days)
    
    # 전체 통계
    total_stats = db.query(
        func.count(APIUsageLogDB.id).label('total'),
        func.sum(case((APIUsageLogDB.success == 1, 1), else_=0)).label('success'),
        func.sum(case((APIUsageLogDB.success == 0, 1), else_=0)).label('failed'),
        func.coalesce(func.sum(APIUsageLogDB.input_tokens), 0).label('input_tokens'),
        func.coalesce(func.sum(APIUsageLogDB.output_tokens), 0).label('output_tokens'),
        func.coalesce(func.sum(APIUsageLogDB.estimated_cost), 0).label('cost')
    ).filter(APIUsageLogDB.created_at >= start_date).first()
    
    # 작업별 통계
    by_operation = {}
    operation_stats = db.query(
        APIUsageLogDB.operation,
        func.count(APIUsageLogDB.id).label('count'),
        func.coalesce(func.sum(APIUsageLogDB.estimated_cost), 0).label('cost')
    ).filter(
        APIUsageLogDB.created_at >= start_date
    ).group_by(APIUsageLogDB.operation).all()
    
    for op in operation_stats:
        by_operation[op.operation] = {
            'count': op.count,
            'cost': round(float(op.cost), 6)
        }
    
    # 모델별 통계
    by_model = {}
    model_stats = db.query(
        APIUsageLogDB.model_name,
        func.count(APIUsageLogDB.id).label('count'),
        func.coalesce(func.sum(APIUsageLogDB.estimated_cost), 0).label('cost')
    ).filter(
        APIUsageLogDB.created_at >= start_date
    ).group_by(APIUsageLogDB.model_name).all()
    
    for m in model_stats:
        by_model[m.model_name] = {
            'count': m.count,
            'cost': round(float(m.cost), 6)
        }
    
    # 일별 사용량 (최근 7일)
    daily_usage = []
    for i in range(7):
        day = datetime.now().date() - timedelta(days=i)
        day_start = datetime.combine(day, datetime.min.time())
        day_end = datetime.combine(day, datetime.max.time())
        
        day_stats = db.query(
            func.count(APIUsageLogDB.id).label('count'),
            func.coalesce(func.sum(APIUsageLogDB.estimated_cost), 0).label('cost')
        ).filter(
            APIUsageLogDB.created_at >= day_start,
            APIUsageLogDB.created_at <= day_end
        ).first()
        
        daily_usage.append({
            'date': day.isoformat(),
            'count': day_stats.count or 0,
            'cost': round(float(day_stats.cost or 0), 6)
        })
    
    daily_usage.reverse()  # 오래된 날짜부터
    
    # 최근 로그 (최근 20개)
    recent_logs = db.query(APIUsageLogDB).order_by(
        desc(APIUsageLogDB.created_at)
    ).limit(20).all()
    
    stats = APIUsageStats(
        total_calls=total_stats.total or 0,
        successful_calls=int(total_stats.success or 0),
        failed_calls=int(total_stats.failed or 0),
        total_input_tokens=int(total_stats.input_tokens or 0),
        total_output_tokens=int(total_stats.output_tokens or 0),
        total_estimated_cost=round(float(total_stats.cost or 0), 6),
        by_operation=by_operation,
        by_model=by_model,
        daily_usage=daily_usage
    )
    
    return APIUsageResponse(
        stats=stats,
        recent_logs=[db_to_usage_log(log) for log in recent_logs]
    )

@router.delete("/logs")
async def clear_usage_logs(db: Session = Depends(get_db)):
    """사용량 로그 초기화"""
    db.query(APIUsageLogDB).delete()
    db.commit()
    return {"message": "사용량 로그가 초기화되었습니다."}
