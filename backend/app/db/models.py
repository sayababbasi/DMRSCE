from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Boolean, ForeignKey, LargeBinary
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


class YouTubeVideo(Base):
    __tablename__ = "youtube_videos"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    video_id = Column(String(50), unique=True, nullable=False, index=True)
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
    transcripts = relationship("YouTubeTranscript", back_populates="video", cascade="all, delete-orphan")
    embeddings = relationship("YouTubeEmbedding", back_populates="video", cascade="all, delete-orphan")
    audio_files = relationship("YouTubeAudioFile", back_populates="video", cascade="all, delete-orphan")
    chunks = relationship("YouTubeTranscriptChunk", back_populates="video", cascade="all, delete-orphan")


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
