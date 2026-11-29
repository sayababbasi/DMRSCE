from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Boolean, ForeignKey, LargeBinary, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import JSONB
from app.db.postgres import Base


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    youtube_videos = relationship("YouTubeVideo", back_populates="owner", cascade="all, delete-orphan")
    qa_history = relationship("YouTubeQAHistory", back_populates="user", cascade="all, delete-orphan")
    summary_history = relationship("YouTubeSummaryHistory", back_populates="user", cascade="all, delete-orphan")
    workspaces = relationship("Workspace", back_populates="owner", cascade="all, delete-orphan")


class Workspace(Base):
    __tablename__ = "workspaces"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    owner = relationship("User", back_populates="workspaces")
    youtube_videos = relationship("YouTubeVideo", back_populates="workspace", cascade="all, delete-orphan")
    pdfs = relationship("PDFDocument", back_populates="workspace", cascade="all, delete-orphan")
    chat_sessions = relationship("ChatSession", back_populates="workspace", cascade="all, delete-orphan")


class ChatSession(Base):
    __tablename__ = "chat_sessions"
    
    id = Column(String(100), primary_key=True, index=True) # uuid
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    workspace = relationship("Workspace", back_populates="chat_sessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), ForeignKey("chat_sessions.id"), nullable=False, index=True)
    role = Column(String(50), nullable=False) # 'user' or 'assistant'
    text = Column(Text, nullable=False)
    citations = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    session = relationship("ChatSession", back_populates="messages")


class YouTubeVideo(Base):
    __tablename__ = "youtube_videos"
    __table_args__ = (
        UniqueConstraint('user_id', 'video_id', name='uq_user_video_id'),
    )
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=True, index=True)
    
    # video_id is indexed but NOT unique - uniqueness is enforced by composite constraint (user_id, video_id)
    video_id = Column(String(50), nullable=False, index=True)
    video_url = Column(String(500), nullable=False)
    title = Column(String(500))
    description = Column(Text)
    channel_name = Column(String(500))
    channel_id = Column(String(100))
    
    duration_seconds = Column(Integer)
    view_count = Column(Integer)
    like_count = Column(Integer)
    published_at = Column(DateTime(timezone=True))
    
    audio_file_path = Column(String(1000))
    wav_file_path = Column(String(1000))
    transcription_file_path = Column(String(1000))
    
    is_downloaded = Column(Boolean, default=False)
    is_transcribed = Column(Boolean, default=False)
    is_indexed = Column(Boolean, default=False)
    
    total_segments = Column(Integer, default=0)
    total_chunks = Column(Integer, default=0)
    transcription_model = Column(String(100))
    transcription_accuracy = Column(Float)
    chunk_strategy = Column(String(50))
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    transcribed_at = Column(DateTime(timezone=True))
    
    owner = relationship("User", back_populates="youtube_videos")
    workspace = relationship("Workspace", back_populates="youtube_videos")
    transcripts = relationship("YouTubeTranscript", back_populates="video", cascade="all, delete-orphan")
    embeddings = relationship("YouTubeEmbedding", back_populates="video", cascade="all, delete-orphan")
    audio_files = relationship("YouTubeAudioFile", back_populates="video", cascade="all, delete-orphan")
    chunks = relationship("YouTubeTranscriptChunk", back_populates="video", cascade="all, delete-orphan")
    qa_history = relationship("YouTubeQAHistory", back_populates="video", cascade="all, delete-orphan")
    summary_history = relationship("YouTubeSummaryHistory", back_populates="video", cascade="all, delete-orphan")


class YouTubeTranscript(Base):
    __tablename__ = "youtube_transcripts"
    
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("youtube_videos.id"), nullable=False, index=True)
    
    segment_index = Column(Integer, nullable=False)
    segment_text = Column(Text, nullable=False)
    segment_length = Column(Integer, nullable=False)
    
    start_time = Column(Float, nullable=False)
    end_time = Column(Float, nullable=False)
    duration = Column(Float)
    
    confidence_score = Column(Float)
    no_speech_prob = Column(Float)
    compression_ratio = Column(Float)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    video = relationship("YouTubeVideo", back_populates="transcripts")
    embedding = relationship("YouTubeEmbedding", back_populates="transcript", uselist=False, cascade="all, delete-orphan")


class YouTubeEmbedding(Base):
    __tablename__ = "youtube_embeddings"
    
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("youtube_videos.id"), nullable=False, index=True)
    transcript_id = Column(Integer, ForeignKey("youtube_transcripts.id"), unique=True, nullable=False, index=True)
    
    qdrant_point_id = Column(String(100), unique=True, nullable=False, index=True)
    qdrant_collection = Column(String(100), default="youtube_transcripts")
    
    embedding_model = Column(String(200), nullable=False)
    embedding_dimension = Column(Integer, default=384)
    similarity_score = Column(Float)  # Calculated during query/search operations, not during indexing
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    video = relationship("YouTubeVideo", back_populates="embeddings")
    transcript = relationship("YouTubeTranscript", back_populates="embedding")


class YouTubeAudioFile(Base):
    __tablename__ = "youtube_audio_files"
    
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("youtube_videos.id"), nullable=False, index=True)
    
    file_type = Column(String(50), nullable=False)
    file_path = Column(String(1000), nullable=False)
    file_size = Column(Integer, nullable=False)
    
    sample_rate = Column(Integer)
    channels = Column(Integer)
    bitrate = Column(Integer)
    duration_seconds = Column(Float)
    
    is_processed = Column(Boolean, default=False)
    processing_notes = Column(Text)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    video = relationship("YouTubeVideo", back_populates="audio_files")


class YouTubeTranscriptChunk(Base):
    __tablename__ = "youtube_transcript_chunks"

    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("youtube_videos.id"), nullable=False, index=True)

    chunk_uid = Column(String(64), unique=True, nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    strategy = Column(String(50), nullable=False)
    chunk_priority = Column(Integer)

    text = Column(Text, nullable=False)
    text_length = Column(Integer, nullable=False)
    start_time = Column(Float, nullable=False)
    end_time = Column(Float, nullable=False)
    duration = Column(Float, nullable=False)
    num_segments = Column(Integer, nullable=False)
    avg_confidence = Column(Float)
    segment_indices = Column(Text)
    
    embedding = Column(LargeBinary)
    embedding_model = Column(String(200))
    embedding_dimension = Column(Integer)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    video = relationship("YouTubeVideo", back_populates="chunks")


class YouTubeQAHistory(Base):
    """Store QA history for users"""
    __tablename__ = "youtube_qa_history"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    video_id = Column(Integer, ForeignKey("youtube_videos.id"), nullable=False, index=True)
    
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    confidence = Column(Float)
    
    # Store sources as JSON
    sources = Column(JSONB)
    
    # Model info
    model_name = Column(String(100), default="llama-3.1-8b-instruct")
    tokens_used = Column(Integer)
    chunks_used = Column(Integer)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    user = relationship("User", back_populates="qa_history")
    video = relationship("YouTubeVideo", back_populates="qa_history")


class YouTubeSummaryHistory(Base):
    """Store summary history for users"""
    __tablename__ = "youtube_summary_history"
    __table_args__ = (
        UniqueConstraint('user_id', 'video_id', 'summary_type', 'use_sections', name='uq_user_video_summary_type'),
    )
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    video_id = Column(Integer, ForeignKey("youtube_videos.id"), nullable=False, index=True)
    
    summary = Column(Text, nullable=False)
    summary_type = Column(String(50), default="medium")  # short, medium, detailed
    
    # Store key points as JSON
    key_points = Column(JSONB)
    key_points_count = Column(Integer, default=0)
    
    # Model info
    model_name = Column(String(100), default="llama-3.1-8b-instruct")
    tokens_used = Column(Integer)
    
    # Section-based summary (if used)
    sections = Column(JSONB)
    use_sections = Column(Boolean, default=False)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    user = relationship("User", back_populates="summary_history")
    video = relationship("YouTubeVideo", back_populates="summary_history")


# ============================================
# PDF MODULE MODELS
# ============================================

class PDFDocument(Base):
    """Uploaded PDF documents"""
    __tablename__ = "pdf_documents"

    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=True, index=True)
    filename = Column(String(255), unique=True, nullable=False, index=True)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer)  # in bytes
    total_pages = Column(Integer)
    total_chunks = Column(Integer)
    upload_date = Column(DateTime(timezone=True), server_default=func.now())
    processed_date = Column(DateTime)
    status = Column(String(50), default="processing")  # processing, completed, failed

    # Metadata
    title = Column(String(500))
    author = Column(String(255))

    # Relationships
    chunks = relationship(
        "PDFChunk", back_populates="document", cascade="all, delete-orphan"
    )
    queries = relationship(
        "QueryLog", back_populates="document", cascade="all, delete-orphan"
    )
    summaries = relationship(
        "SummaryLog", back_populates="document", cascade="all, delete-orphan"
    )
    workspace = relationship("Workspace", back_populates="pdfs")


class PDFChunk(Base):
    """Text chunks from PDFs"""
    __tablename__ = "pdf_chunks"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("pdf_documents.id"), nullable=False)
    chunk_id = Column(String(100), unique=True, index=True)  # UUID from Qdrant
    chunk_index = Column(Integer)
    text = Column(Text, nullable=False)
    embedding_dimension = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationship
    document = relationship("PDFDocument", back_populates="chunks")


class QueryLog(Base):
    """User questions and AI responses"""
    __tablename__ = "query_logs"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("pdf_documents.id"), nullable=True)

    # Query details
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)

    # RAG metrics
    confidence = Column(Float)
    total_sources = Column(Integer)
    top_k = Column(Integer)
    processing_time = Column(Float)  # in seconds

    # Sources used (JSON array)
    sources = Column(JSONB)

    query_date = Column(DateTime(timezone=True), server_default=func.now())

    # Relationship
    document = relationship("PDFDocument", back_populates="queries")


class SummaryLog(Base):
    """PDF summaries generated"""
    __tablename__ = "summary_logs"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("pdf_documents.id"), nullable=False)

    # Summary details
    summary_text = Column(Text, nullable=False)
    summary_length = Column(String(20))  # small, medium, large
    word_count = Column(Integer)
    processing_time = Column(Float)
    key_points = Column(JSONB, nullable=True)

    generated_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationship
    document = relationship("PDFDocument", back_populates="summaries")


class SystemMetrics(Base):
    """System performance metrics"""
    __tablename__ = "system_metrics"

    id = Column(Integer, primary_key=True, index=True)

    metric_type = Column(String(50))
    total_count = Column(Integer)
    avg_processing_time = Column(Float)
    success_count = Column(Integer)
    error_count = Column(Integer)

    date = Column(DateTime(timezone=True), server_default=func.now())


class EvaluationLog(Base):
    """Evaluation metrics and latency tracking for RAG queries"""
    __tablename__ = "evaluation_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    query_id = Column(Integer, ForeignKey("query_logs.id"), nullable=False, index=True)
    
    faithfulness = Column(Float, nullable=True)
    answer_relevance = Column(Float, nullable=True)
    context_precision = Column(Float, nullable=True)
    context_recall = Column(Float, nullable=True)
    mrr = Column(Float, nullable=True)
    
    # Latency breakdowns (in milliseconds)
    embedding_ms = Column(Integer, nullable=True)
    search_ms = Column(Integer, nullable=True)
    rerank_ms = Column(Integer, nullable=True)
    generation_ms = Column(Integer, nullable=True)
    total_ms = Column(Integer, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationship
    query = relationship("QueryLog", backref="evaluation_logs")


# ============================================
# STUDY AIDS MODELS (Phase 3)
# ============================================

class StudyFlashcard(Base):
    """Flashcard with Leitner spaced repetition tracking"""
    __tablename__ = "study_flashcards"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    source_type = Column(String(20), nullable=False)  # 'pdf' or 'youtube'
    source_id = Column(Integer, nullable=False)  # document_id or video_id

    front_text = Column(Text, nullable=False)
    back_text = Column(Text, nullable=False)

    # Leitner spaced repetition
    box_level = Column(Integer, default=1)  # 1-5
    next_review = Column(DateTime(timezone=True), server_default=func.now())
    times_reviewed = Column(Integer, default=0)
    times_correct = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class QuizSession(Base):
    """Adaptive quiz session"""
    __tablename__ = "quiz_sessions"

    id = Column(String(100), primary_key=True, index=True)  # UUID
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    source_type = Column(String(20), nullable=False)
    source_id = Column(Integer, nullable=False)

    difficulty = Column(String(20), default="medium")  # easy/medium/hard/adaptive
    total_questions = Column(Integer, default=0)
    correct_answers = Column(Integer, default=0)
    score = Column(Float, default=0.0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)

    questions = relationship("QuizQuestion", back_populates="session", cascade="all, delete-orphan")


class QuizQuestion(Base):
    """Individual MCQ question within a quiz session"""
    __tablename__ = "quiz_questions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), ForeignKey("quiz_sessions.id"), nullable=False, index=True)

    question_text = Column(Text, nullable=False)
    options = Column(JSONB, nullable=False)  # Array of 4 choices
    correct_index = Column(Integer, nullable=False)  # 0-3

    user_answer = Column(Integer, nullable=True)
    is_correct = Column(Boolean, nullable=True)
    difficulty_level = Column(String(20), default="medium")
    explanation = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("QuizSession", back_populates="questions")


class ConceptNode(Base):
    """Mind map node"""
    __tablename__ = "concept_nodes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    source_type = Column(String(20), nullable=False)
    source_id = Column(Integer, nullable=False)

    node_id = Column(String(100), nullable=False)  # e.g. "n1"
    label = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ConceptEdge(Base):
    """Mind map edge"""
    __tablename__ = "concept_edges"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    source_type = Column(String(20), nullable=False)
    source_id = Column(Integer, nullable=False)

    source_node_id = Column(String(100), nullable=False)
    target_node_id = Column(String(100), nullable=False)
    label = Column(String(255), nullable=True)  # verb describing relationship

    created_at = Column(DateTime(timezone=True), server_default=func.now())
