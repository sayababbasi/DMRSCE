import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.db.postgres import get_db
from app.db.models import (
    StudyFlashcard, QuizSession, QuizQuestion,
    ConceptNode, ConceptEdge,
    PDFDocument, PDFChunk, YouTubeVideo, YouTubeTranscriptChunk, User
)
from app.ml.study.study_generator import StudyGenerator
from app.api.auth import get_current_user_dependency

router = APIRouter(prefix="/api/study", tags=["study"])

# ── Request/Response Models ──────────────────────────────────

class GenerateFlashcardsRequest(BaseModel):
    source_type: str  # "pdf" or "youtube"
    source_id: int
    count: int = 10

class ReviewFlashcardRequest(BaseModel):
    correct: bool

class StartQuizRequest(BaseModel):
    source_type: str
    source_id: int
    difficulty: str = "medium"
    question_count: int = 5

class AnswerQuestionRequest(BaseModel):
    question_id: int
    answer_index: int



# ── Helpers ──────────────────────────────────────────────────

def _get_chunks_text(source_type: str, source_id: int, db: Session) -> list[str]:
    """Retrieve text chunks from a source document/video."""
    if source_type == "pdf":
        doc = db.query(PDFDocument).filter(PDFDocument.id == source_id).first()
        if not doc:
            raise HTTPException(status_code=404, detail="PDF document not found")
        chunks = db.query(PDFChunk).filter(PDFChunk.document_id == source_id).all()
        return [str(c.text) for c in chunks if c.text]
    elif source_type == "youtube":
        video = db.query(YouTubeVideo).filter(YouTubeVideo.id == source_id).first()
        if not video:
            raise HTTPException(status_code=404, detail="YouTube video not found")
        chunks = db.query(YouTubeTranscriptChunk).filter(
            YouTubeTranscriptChunk.video_id == source_id
        ).all()
        return [str(c.text) for c in chunks if c.text]
    else:
        raise HTTPException(status_code=400, detail="source_type must be 'pdf' or 'youtube'")


def _leitner_next_review(box_level: int) -> datetime:
    """Calculate next review date based on Leitner box level."""
    intervals = {1: 1, 2: 3, 3: 7, 4: 14, 5: 30}
    days = intervals.get(box_level, 1)
    return datetime.now(timezone.utc) + timedelta(days=days)


# ── Flashcard Endpoints ──────────────────────────────────────

@router.post("/flashcards/generate")
def generate_flashcards(
    req: GenerateFlashcardsRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dependency)
):
    chunks_text = _get_chunks_text(req.source_type, req.source_id, db)
    if not chunks_text:
        raise HTTPException(status_code=400, detail="No content found for this source")

    generator = StudyGenerator()
    cards = generator.generate_flashcards(chunks_text, count=req.count)

    if not cards:
        raise HTTPException(status_code=500, detail="Failed to generate flashcards. Try again.")

    saved = []
    for card in cards:
        fc = StudyFlashcard(
            user_id=current_user.id,
            source_type=req.source_type,
            source_id=req.source_id,
            front_text=card["front"],
            back_text=card["back"],
            box_level=1
        )
        db.add(fc)
        db.flush()
        saved.append({
            "id": fc.id,
            "front": fc.front_text,
            "back": fc.back_text,
            "box_level": fc.box_level
        })
    db.commit()

    return {"flashcards": saved, "count": len(saved)}


@router.get("/flashcards")
def get_flashcards(
    source_type: Optional[str] = None,
    source_id: Optional[int] = None,
    due_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dependency)
):
    query = db.query(StudyFlashcard).filter(StudyFlashcard.user_id == current_user.id)

    if source_type:
        query = query.filter(StudyFlashcard.source_type == source_type)
    if source_id:
        query = query.filter(StudyFlashcard.source_id == source_id)
    if due_only:
        query = query.filter(StudyFlashcard.next_review <= func.now())

    cards = query.order_by(StudyFlashcard.next_review.asc()).all()

    return [{
        "id": c.id,
        "front": c.front_text,
        "back": c.back_text,
        "box_level": c.box_level,
        "next_review": c.next_review,
        "times_reviewed": c.times_reviewed,
        "times_correct": c.times_correct,
        "source_type": c.source_type,
        "source_id": c.source_id
    } for c in cards]


@router.post("/flashcards/{card_id}/review")
def review_flashcard(
    card_id: int,
    req: ReviewFlashcardRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dependency)
):
    card = db.query(StudyFlashcard).filter(
        StudyFlashcard.id == card_id,
        StudyFlashcard.user_id == current_user.id
    ).first()

    if not card:
        raise HTTPException(status_code=404, detail="Flashcard not found")

    card.times_reviewed = card.times_reviewed + 1  # type: ignore

    if req.correct:
        card.times_correct = card.times_correct + 1  # type: ignore
        card.box_level = min(card.box_level + 1, 5)  # type: ignore
    else:
        card.box_level = 1  # type: ignore

    card.next_review = _leitner_next_review(int(card.box_level))  # type: ignore
    db.commit()

    return {
        "id": card.id,
        "box_level": card.box_level,
        "next_review": card.next_review,
        "times_reviewed": card.times_reviewed,
        "times_correct": card.times_correct
    }


# ── Quiz Endpoints ───────────────────────────────────────────

@router.post("/quiz/start")
def start_quiz(
    req: StartQuizRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dependency)
):
    chunks_text = _get_chunks_text(req.source_type, req.source_id, db)
    if not chunks_text:
        raise HTTPException(status_code=400, detail="No content found for this source")

    generator = StudyGenerator()
    questions = generator.generate_quiz(
        chunks_text,
        difficulty=req.difficulty,
        count=req.question_count
    )

    if not questions:
        raise HTTPException(status_code=500, detail="Failed to generate quiz. Try again.")

    session_id = str(uuid.uuid4())
    session = QuizSession(
        id=session_id,
        user_id=current_user.id,
        source_type=req.source_type,
        source_id=req.source_id,
        difficulty=req.difficulty,
        total_questions=len(questions)
    )
    db.add(session)

    saved_questions = []
    for q in questions:
        qq = QuizQuestion(
            session_id=session_id,
            question_text=q["question"],
            options=q["options"],
            correct_index=q["correct_index"],
            difficulty_level=q.get("difficulty_level", req.difficulty),
            explanation=q.get("explanation", "")
        )
        db.add(qq)
        db.flush()
        saved_questions.append({
            "id": qq.id,
            "question": qq.question_text,
            "options": qq.options,
            "difficulty_level": qq.difficulty_level
        })

    db.commit()

    return {
        "session_id": session_id,
        "difficulty": req.difficulty,
        "total_questions": len(saved_questions),
        "questions": saved_questions
    }


@router.post("/quiz/{session_id}/answer")
def answer_question(
    session_id: str,
    req: AnswerQuestionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dependency)
):
    session = db.query(QuizSession).filter(
        QuizSession.id == session_id,
        QuizSession.user_id == current_user.id
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Quiz session not found")

    question = db.query(QuizQuestion).filter(
        QuizQuestion.id == req.question_id,
        QuizQuestion.session_id == session_id
    ).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    is_correct = req.answer_index == question.correct_index
    question.user_answer = req.answer_index  # type: ignore
    question.is_correct = is_correct  # type: ignore

    if is_correct:
        session.correct_answers = session.correct_answers + 1  # type: ignore

    # Update score
    answered = db.query(QuizQuestion).filter(
        QuizQuestion.session_id == session_id,
        QuizQuestion.user_answer.isnot(None)
    ).count()

    session.score = float((session.correct_answers / max(answered, 1)) * 100)  # type: ignore

    # Check if all questions answered
    if answered >= session.total_questions:
        session.completed_at = datetime.now(timezone.utc)  # type: ignore

    db.commit()

    return {
        "is_correct": is_correct,
        "correct_index": question.correct_index,
        "explanation": question.explanation,
        "score": session.score,
        "answered": answered,
        "total": session.total_questions,
        "completed": session.completed_at is not None
    }


@router.get("/quiz/{session_id}/results")
def get_quiz_results(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dependency)
):
    session = db.query(QuizSession).filter(
        QuizSession.id == session_id,
        QuizSession.user_id == current_user.id
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Quiz session not found")

    questions = db.query(QuizQuestion).filter(
        QuizQuestion.session_id == session_id
    ).order_by(QuizQuestion.id).all()

    return {
        "session_id": session.id,
        "difficulty": session.difficulty,
        "total_questions": session.total_questions,
        "correct_answers": session.correct_answers,
        "score": session.score,
        "completed": session.completed_at is not None,
        "questions": [{
            "id": q.id,
            "question": q.question_text,
            "options": q.options,
            "correct_index": q.correct_index,
            "user_answer": q.user_answer,
            "is_correct": q.is_correct,
            "explanation": q.explanation,
            "difficulty_level": q.difficulty_level
        } for q in questions]
    }




# ── Study Analytics ──────────────────────────────────────────

@router.get("/analytics")
def get_study_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_dependency)
):
    # Flashcard stats
    total_cards = db.query(StudyFlashcard).filter(
        StudyFlashcard.user_id == current_user.id
    ).count()

    total_reviews = db.query(func.sum(StudyFlashcard.times_reviewed)).filter(
        StudyFlashcard.user_id == current_user.id
    ).scalar() or 0

    total_correct = db.query(func.sum(StudyFlashcard.times_correct)).filter(
        StudyFlashcard.user_id == current_user.id
    ).scalar() or 0

    due_cards = db.query(StudyFlashcard).filter(
        StudyFlashcard.user_id == current_user.id,
        StudyFlashcard.next_review <= func.now()
    ).count()

    # Box distribution
    box_dist = {}
    for level in range(1, 6):
        box_dist[f"box_{level}"] = db.query(StudyFlashcard).filter(
            StudyFlashcard.user_id == current_user.id,
            StudyFlashcard.box_level == level
        ).count()

    # Quiz stats
    total_quizzes = db.query(QuizSession).filter(
        QuizSession.user_id == current_user.id,
        QuizSession.completed_at.isnot(None)
    ).count()

    avg_score = db.query(func.avg(QuizSession.score)).filter(
        QuizSession.user_id == current_user.id,
        QuizSession.completed_at.isnot(None)
    ).scalar() or 0.0

    return {
        "flashcards": {
            "total_cards": total_cards,
            "total_reviews": int(total_reviews),
            "total_correct": int(total_correct),
            "accuracy": round(total_correct / max(total_reviews, 1) * 100, 1),
            "due_cards": due_cards,
            "box_distribution": box_dist
        },
        "quizzes": {
            "total_quizzes": total_quizzes,
            "avg_score": round(float(avg_score), 1)
        }
    }
