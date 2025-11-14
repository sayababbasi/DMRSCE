from sqlalchemy.orm import Session
from app.db.postgres import get_db, SessionLocal
from app.db.models import (
    YouTubeVideo, YouTubeTranscript, YouTubeEmbedding, YouTubeAudioFile, User
)


def example_save_youtube_video(db: Session, user_id: int, video_id: str, video_url: str, title: str):
    video = YouTubeVideo(
        user_id=user_id,
        video_id=video_id,
        video_url=video_url,
        title=title,
        channel_name="Channel Name",
        duration_seconds=300,
        is_downloaded=True,
        is_transcribed=False
    )
    
    db.add(video)
    db.commit()
    db.refresh(video)
    
    print(f"YouTube video saved with ID: {video.id}")
    return video


def example_save_transcript_segments(db: Session, video_id: int, segments: list):
    saved_segments = []
    
    for idx, segment in enumerate(segments):
        transcript = YouTubeTranscript(
            video_id=video_id,
            segment_index=idx,
            segment_text=segment["text"],
            segment_length=len(segment["text"]),
            start_time=segment["start"],
            end_time=segment["end"],
            duration=segment["end"] - segment["start"],
            confidence_score=segment.get("confidence", 0.0)
        )
        db.add(transcript)
        saved_segments.append(transcript)
    
    db.commit()
    
    video = db.query(YouTubeVideo).filter(YouTubeVideo.id == video_id).first()
    if video:
        video.total_segments = len(saved_segments)
        video.is_transcribed = True
        db.commit()
    
    print(f"Saved {len(saved_segments)} transcript segments for video {video_id}")
    return saved_segments


def example_save_youtube_embedding(db: Session, video_id: int, transcript_id: int, qdrant_point_id: str):
    embedding = YouTubeEmbedding(
        video_id=video_id,
        transcript_id=transcript_id,
        qdrant_point_id=qdrant_point_id,
        qdrant_collection="youtube_transcripts",
        embedding_model="all-MiniLM-L6-v2",
        embedding_dimension=384
    )
    
    db.add(embedding)
    db.commit()
    db.refresh(embedding)
    
    print(f"Embedding saved with Qdrant point ID: {qdrant_point_id}")
    return embedding


def example_save_audio_file(db: Session, video_id: int, file_path: str, file_type: str):
    audio_file = YouTubeAudioFile(
        video_id=video_id,
        file_type=file_type,
        file_path=file_path,
        file_size=1024000,
        sample_rate=16000,
        channels=1,
        duration_seconds=300.0
    )
    
    db.add(audio_file)
    db.commit()
    db.refresh(audio_file)
    
    print(f"Audio file saved: {audio_file.file_type}")
    return audio_file


def example_query_video_transcripts(db: Session, video_id: int):
    transcripts = db.query(YouTubeTranscript).filter(
        YouTubeTranscript.video_id == video_id
    ).order_by(YouTubeTranscript.start_time).all()
    
    return transcripts


def example_query_with_relationships(db: Session, video_id: int):
    video = db.query(YouTubeVideo).filter(
        YouTubeVideo.id == video_id
    ).first()
    
    if video:
        print(f"Video: {video.title}")
        print(f"Transcripts: {len(video.transcripts)}")
        print(f"Embeddings: {len(video.embeddings)}")
        print(f"Audio files: {len(video.audio_files)}")
    
    return video
