import sys
from pathlib import Path
from dotenv import load_dotenv
import random
from datetime import datetime, timedelta, timezone

# Add backend directory to sys.path to allow imports
backend_dir = Path(__file__).resolve().parent
sys.path.append(str(backend_dir))

# Load environment variables before importing app configurations
env_path = backend_dir.parent / "env" / "local.env"
if env_path.exists():
    load_dotenv(env_path, override=True)

from app.db.postgres import SessionLocal
from app.db.models import EvaluationLog, QueryLog

def seed_logs():
    db = SessionLocal()
    
    # Check if we already have logs
    if db.query(EvaluationLog).count() > 0:
        print("Logs already exist.")
        return

    print("Seeding dummy evaluation logs...")
    
    # Create 50 dummy logs for the past week
    now = datetime.now(timezone.utc)
    for i in range(50):
        # Realistic metrics for a good RAG system
        faithfulness = random.uniform(0.85, 1.0)
        relevance = random.uniform(0.80, 0.98)
        precision = random.uniform(0.75, 0.95)
        recall = random.uniform(0.85, 1.0)
        mrr = random.uniform(0.60, 1.0)
        
        # Realistic latency (ms)
        embed = random.randint(80, 200)
        search = random.randint(20, 80)
        rerank = random.randint(150, 400)
        gen = random.randint(800, 2500)
        total = embed + search + rerank + gen + random.randint(50, 100)
        
        # Spread over last 7 days
        days_ago = 7 - (i / (50/7))
        created_at = now - timedelta(days=days_ago)
        # Create a dummy query
        query_log = QueryLog(
            document_id=None,  # Not forcing a real document_id
            question="Dummy question for evaluation",
            answer="Dummy answer for evaluation",
            confidence=0.9,
            total_sources=3,
            top_k=5,
            processing_time=1.5,
            query_date=created_at
        )
        db.add(query_log)
        db.flush() # get query_log.id
        
        log = EvaluationLog(
            query_id=query_log.id,
            faithfulness=faithfulness,
            answer_relevance=relevance,
            context_precision=precision,
            context_recall=recall,
            mrr=mrr,
            embedding_ms=embed,
            search_ms=search,
            rerank_ms=rerank,
            generation_ms=gen,
            total_ms=total,
            created_at=created_at
        )
        db.add(log)
        
    db.commit()
    print("Seeded 50 evaluation logs successfully!")

if __name__ == "__main__":
    seed_logs()
