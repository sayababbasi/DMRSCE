import re

file_path = "backend/app/api/yt_qa.py"
with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Remove _generate_yt_summary_background and _active_yt_summaries
bg_func_pattern = re.compile(
    r'_active_yt_summaries = set\(\)\s*'
    r'def _generate_yt_summary_background\(.*?'
    r'finally:\s*'
    r'db\.close\(\)\s*'
    r'_active_yt_summaries\.discard\(task_key\)',
    re.DOTALL
)
content = bg_func_pattern.sub('', content)

# 2. Replace summarize_youtube_video with synchronous version
# First, find the def summarize_youtube_video and replace its body.
# The body ends with `except Exception as error:\n        logger.exception("Summarization failed")\n        raise HTTPException(status_code=500, detail=str(error)) from error`
old_summarize_pattern = re.compile(
    r'async def summarize_youtube_video\(.*?'
    r'except Exception as error:\s*'
    r'logger\.exception\("Summarization failed"\)\s*'
    r'raise HTTPException\(status_code=500, detail=str\(error\)\) from error',
    re.DOTALL
)

new_summarize = """async def summarize_youtube_video(
    payload: YouTubeSummarizeRequest,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    try:
        user_id = payload.user_id
        if not user_id:
            user_id = current_user.id
            logger.info(f"Auto-detected user_id: {user_id} from token")
        elif not current_user.is_admin and user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to summarize for this user")
        
        youtube_video_id = payload.youtube_video_id if payload.youtube_video_id and payload.youtube_video_id != "string" else None
        video_id = payload.video_id if payload.video_id and payload.video_id > 0 else None
        
        if youtube_video_id:
            extracted_id = _extract_youtube_id(youtube_video_id)
            if extracted_id:
                youtube_video_id = extracted_id
            elif len(youtube_video_id) != 11:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid YouTube video ID format. Expected 11 characters or valid YouTube URL"
                )
        
        video = None
        video_query = db.query(YouTubeVideo).filter(YouTubeVideo.user_id == user_id)
        if video_id:
            video = video_query.filter(YouTubeVideo.id == video_id).first()
        elif youtube_video_id:
            video = video_query.filter(YouTubeVideo.video_id == youtube_video_id).first()
        
        if not video:
            raise HTTPException(
                status_code=404,
                detail="Video not found. Please process the video first using POST /api/youtube/process"
            )
        
        if not video.is_transcribed:
            raise HTTPException(
                status_code=400,
                detail="Video has not been transcribed yet. Please process the video first."
            )
        
        existing_summary = None
        if user_id and user_id > 0:
            existing_summary = db.query(YouTubeSummaryHistory).filter(
                YouTubeSummaryHistory.user_id == user_id,
                YouTubeSummaryHistory.video_id == video.id,
                YouTubeSummaryHistory.summary_type == payload.summary_type,
                YouTubeSummaryHistory.use_sections == payload.use_sections
            ).order_by(YouTubeSummaryHistory.created_at.desc()).first()
        
        if existing_summary and not payload.force:
            logger.info(f"Returning existing summary (ID: {existing_summary.id}) for video {video.id}, user {user_id}")
            return {
                "status": "success",
                "video_id": video.id,
                "youtube_video_id": video.video_id,
                "video_title": video.title,
                "summary_history_id": existing_summary.id,
                "summary": existing_summary.summary,
                "summary_type": existing_summary.summary_type,
                "key_points": existing_summary.key_points or [],
                "key_points_count": existing_summary.key_points_count or 0,
                "sections": existing_summary.sections if existing_summary.use_sections else None,
                "model": existing_summary.model_name or "llama-3.1-8b-instruct",
                "tokens_used": existing_summary.tokens_used or 0,
                "from_cache": True
            }

        import time
        start_time = time.time()
        
        video_info = {
            "video_id": video.id,
            "youtube_video_id": video.video_id,
            "title": video.title,
            "channel_name": video.channel_name,
            "duration_seconds": video.duration_seconds,
            "video_url": video.video_url
        }

        summarization_engine = get_summarization_engine()
        
        chunks = db.query(YouTubeTranscriptChunk).filter(
            YouTubeTranscriptChunk.video_id == video.id
        ).order_by(YouTubeTranscriptChunk.chunk_index).all()
        
        result = {}
        if not chunks:
            transcripts = db.query(YouTubeTranscript).filter(
                YouTubeTranscript.video_id == video.id
            ).order_by(YouTubeTranscript.segment_index).all()
            
            if not transcripts:
                raise HTTPException(status_code=400, detail="No transcript found for video")
            
            transcript_text = clean_text(" ".join([t.segment_text for t in transcripts]))
            
            if not transcript_text or len(transcript_text.strip()) < 50:
                raise HTTPException(status_code=400, detail="Transcript too short for video")
            
            result = summarization_engine.summarize_transcript(
                transcript_text=transcript_text,
                summary_type=payload.summary_type,
                video_info=video_info
            )
        else:
            truncation_ratios = {
                "short": 0.4,
                "medium": 0.8,
                "detailed": 1.0
            }
            
            ratio = truncation_ratios.get(payload.summary_type, 0.7)
            num_chunks_to_use = max(1, int(len(chunks) * ratio))
            
            if payload.summary_type == "short" and len(chunks) > 5:
                first_count = max(1, int(len(chunks) * 0.3))
                last_count = max(1, int(len(chunks) * 0.1))
                selected_chunks = chunks[:first_count] + chunks[-last_count:]
            else:
                selected_chunks = chunks[:num_chunks_to_use]
            
            logger.info(
                f"Using {len(selected_chunks)}/{len(chunks)} chunks for {payload.summary_type} summary "
                f"(ratio: {ratio:.0%})"
            )
            
            if payload.use_sections:
                sections = [
                    {
                        "text": clean_text(chunk.text),
                        "start_time": chunk.start_time,
                        "end_time": chunk.end_time,
                        "chunk_index": chunk.chunk_index
                    }
                    for chunk in selected_chunks[:20]
                ]
                
                if sections:
                    result = summarization_engine.summarize_by_sections(
                        sections=sections,
                        video_info=video_info
                    )
                else:
                    transcript_text = clean_text(" ".join([chunk.text for chunk in selected_chunks]))
                    result = summarization_engine.summarize_transcript(
                        transcript_text=transcript_text,
                        summary_type=payload.summary_type,
                        video_info=video_info
                    )
            else:
                transcript_text = clean_text(" ".join([chunk.text for chunk in selected_chunks]))
                
                if not transcript_text or len(transcript_text.strip()) < 50:
                    raise HTTPException(status_code=400, detail="Transcript too short for video")
                
                max_lengths = {
                    "short": 2000,
                    "medium": 6000,
                    "detailed": None
                }
                max_length = max_lengths.get(payload.summary_type, 5000)
                
                result = summarization_engine.summarize_transcript(
                    transcript_text=transcript_text,
                    summary_type=payload.summary_type,
                    video_info=video_info,
                    max_length=max_length
                )
        
        processing_time = time.time() - start_time
        processing_time_seconds = round(processing_time, 2)
        
        summary_text = result.get("summary", "").strip()
        has_error = result.get("error") is not None or not summary_text or result.get("tokens_used", 0) == 0
        
        if has_error:
            error_msg = result.get("error", "Summary generation failed")
            raise HTTPException(status_code=500, detail=error_msg)
        
        logger.info(
            f"Summary generation completed in {processing_time_seconds}s "
            f"(type: {payload.summary_type}, tokens: {result.get('tokens_used', 0)})"
        )
        
        summary_history_id = None
        if payload.save_history and user_id and user_id > 0 and summary_text:
            try:
                user = db.query(User).filter(User.id == user_id).first()
                if user:
                    existing_rec = db.query(YouTubeSummaryHistory).filter(
                        YouTubeSummaryHistory.user_id == user_id,
                        YouTubeSummaryHistory.video_id == video.id,
                        YouTubeSummaryHistory.summary_type == payload.summary_type,
                        YouTubeSummaryHistory.use_sections == payload.use_sections
                    ).first()
                    
                    if existing_rec:
                        existing_rec.summary = summary_text
                        existing_rec.key_points = result.get("key_points", [])
                        existing_rec.key_points_count = len(result.get("key_points", []))
                        existing_rec.sections = result.get("sections", []) if payload.use_sections else None
                        existing_rec.model_name = result.get("model", "llama-3.1-8b-instruct")
                        existing_rec.tokens_used = result.get("tokens_used", 0)
                        summary_history_id = existing_rec.id
                    else:
                        summary_history = YouTubeSummaryHistory(
                            user_id=user_id,
                            video_id=video.id,
                            summary=summary_text,
                            summary_type=payload.summary_type,
                            key_points=result.get("key_points", []),
                            key_points_count=len(result.get("key_points", [])),
                            sections=result.get("sections", []) if payload.use_sections else None,
                            use_sections=payload.use_sections,
                            model_name=result.get("model", "llama-3.1-8b-instruct"),
                            tokens_used=result.get("tokens_used", 0)
                        )
                        db.add(summary_history)
                        db.commit()
                        summary_history_id = summary_history.id
            except Exception as e:
                logger.warning(f"Failed to save summary history: {str(e)}")
                db.rollback()

        return {
            "status": "success",
            "video_id": video.id,
            "youtube_video_id": video.video_id,
            "video_title": video.title,
            "summary_history_id": summary_history_id,
            "summary": summary_text,
            "summary_type": payload.summary_type,
            "key_points": result.get("key_points", []),
            "key_points_count": len(result.get("key_points", [])),
            "sections": result.get("sections", []) if payload.use_sections else None,
            "model": result.get("model", "llama-3.1-8b-instruct"),
            "tokens_used": result.get("tokens_used", 0),
            "from_cache": False,
            "processing_time_seconds": processing_time_seconds
        }
        
    except HTTPException:
        raise
    except Exception as error:
        logger.exception("Summarization failed")
        raise HTTPException(status_code=500, detail=str(error)) from error"""

content = old_summarize_pattern.sub(new_summarize, content)

# 3. Fix get_saved_summary - remove the 202 background task check
get_saved_pattern = re.compile(
    r'if not summary:\s*'
    r'# Check if it\'s currently being generated in the background\s*'
    r'task_key = f"\{video\.id\}_\{summary_type\}_\{use_sections\}"\s*'
    r'if task_key in _active_yt_summaries:\s*'
    r'from fastapi\.responses import JSONResponse\s*'
    r'return JSONResponse\(status_code=202, content=\{"status": "processing", "message": "Summary is generating in the background\."\}\)\s*'
    r'raise HTTPException\(\s*status_code=404,'
)
new_get_saved = """if not summary:
            raise HTTPException(
                status_code=404,"""
content = get_saved_pattern.sub(new_get_saved, content)


with open(file_path, "w", encoding="utf-8") as f:
    f.write(content)
print("Updated successfully")
