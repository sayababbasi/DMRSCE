from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Dict, Any

from app.db.postgres import get_db
from app.db.models import EvaluationLog, QueryLog

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

@router.get("/metrics")
def get_metrics(db: Session = Depends(get_db)):
    """Fetch aggregated evaluation metrics"""
    
    metrics = db.query(
        func.avg(EvaluationLog.faithfulness).label('avg_faithfulness'),
        func.avg(EvaluationLog.answer_relevance).label('avg_relevance'),
        func.avg(EvaluationLog.context_precision).label('avg_precision'),
        func.avg(EvaluationLog.context_recall).label('avg_recall'),
        func.avg(EvaluationLog.mrr).label('avg_mrr'),
        func.count(EvaluationLog.id).label('total_evaluations')
    ).first()
    
    if not metrics or metrics.total_evaluations is None or metrics.total_evaluations == 0:
        return {
            "faithfulness": 0.0,
            "answer_relevance": 0.0,
            "context_precision": 0.0,
            "context_recall": 0.0,
            "mrr": 0.0,
            "total_evaluations": 0
        }
        
    return {
        "faithfulness": float(metrics.avg_faithfulness or 0.0),
        "answer_relevance": float(metrics.avg_relevance or 0.0),
        "context_precision": float(metrics.avg_precision or 0.0),
        "context_recall": float(metrics.avg_recall or 0.0),
        "mrr": float(metrics.avg_mrr or 0.0),
        "total_evaluations": metrics.total_evaluations or 0
    }

@router.get("/latency")
def get_latency(db: Session = Depends(get_db), limit: int = 50):
    """Fetch latency breakdowns for charts"""
    
    logs = db.query(EvaluationLog).order_by(EvaluationLog.created_at.desc()).limit(limit).all()
    
    result = []
    for log in reversed(logs):  # Chronological order
        result.append({
            "id": log.id,
            "created_at": log.created_at,
            "embedding_ms": log.embedding_ms or 0,
            "search_ms": log.search_ms or 0,
            "rerank_ms": log.rerank_ms or 0,
            "generation_ms": log.generation_ms or 0,
            "total_ms": log.total_ms or 0
        })
        
    return result
