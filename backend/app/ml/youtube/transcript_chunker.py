from uuid import uuid4
from typing import List, Dict, Any, Optional, Literal
from app.core.config import get_settings

settings = get_settings()


class TranscriptChunker:
    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 100,
        strategy: Literal["time", "sentence", "semantic", "hybrid"] = "hybrid",
        min_chunk_size: int = 100,
        max_chunk_size: int = 1000,
        max_chunk_duration: float = 60.0,
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.strategy = strategy
        self.min_chunk_size = min_chunk_size
        self.max_chunk_size = max_chunk_size
        self.max_chunk_duration = max_chunk_duration

    def chunk_segments(self, segments: List[Dict[str, Any]], video_id: Optional[int] = None) -> List[Dict[str, Any]]:
        if not segments:
            return []

        handlers = {
            "time": self._chunk_by_time,
            "sentence": self._chunk_by_sentence,
            "semantic": self._chunk_by_semantic,
            "hybrid": self._chunk_hybrid,
        }
        handler = handlers.get(self.strategy, self._chunk_hybrid)
        return handler(segments, video_id)

    def _chunk_by_time(self, segments: List[Dict[str, Any]], video_id: Optional[int]) -> List[Dict[str, Any]]:
        chunks: List[Dict[str, Any]] = []
        current: List[Dict[str, Any]] = []
        chunk_text = ""
        chunk_start: Optional[float] = None
        chunk_end: Optional[float] = None
        target_duration = min(self.max_chunk_duration, 60.0)

        for segment in segments:
            text = segment.get("text", "").strip()
            if not text:
                continue

            if chunk_start is None:
                chunk_start = segment.get("start", 0.0)

            current.append(segment)
            chunk_end = segment.get("end", 0.0)
            chunk_text = self._append_text(chunk_text, text)

            if chunk_end - chunk_start >= target_duration:
                chunks.append(
                    self._create_chunk(
                        current,
                        chunk_text,
                        chunk_start,
                        chunk_end,
                        video_id,
                        len(chunks),
                    )
                )
                # Exclude trigger segment (last segment) from overlap to avoid duplication
                segments_before_trigger = current[:-1]  # All segments except the last (trigger) one
                current = self._carry_overlap(segments_before_trigger)
                chunk_text = self._segments_text(current)
                chunk_start = current[0].get("start", chunk_end) if current else None

        if chunk_text:
            chunks.append(
                self._create_chunk(
                    current,
                    chunk_text,
                    chunk_start or 0.0,
                    chunk_end or chunk_start or 0.0,
                    video_id,
                    len(chunks),
                )
            )

        return chunks

    def _chunk_by_sentence(self, segments: List[Dict[str, Any]], video_id: Optional[int]) -> List[Dict[str, Any]]:
        sentence_endings = {".", "!", "?", "।", "。", "\n"}
        return self._chunk_generic(
            segments,
            video_id,
            lambda text, _seg=None: any(text.endswith(mark) for mark in sentence_endings),
        )

    def _chunk_by_semantic(self, segments: List[Dict[str, Any]], video_id: Optional[int]) -> List[Dict[str, Any]]:
        return self._chunk_generic(
            segments,
            video_id,
            lambda _text, seg=None: seg.get("boundary", {}).get("is_natural_break", False),
        )

    def _chunk_hybrid(self, segments: List[Dict[str, Any]], video_id: Optional[int]) -> List[Dict[str, Any]]:
        sentence_endings = {".", "!", "?", "।", "。"}
        sentence_tuple = tuple(sentence_endings)

        def trigger(text: str, seg: Dict[str, Any]) -> bool:
            boundary = seg.get("boundary", {})
            if text.endswith(sentence_tuple):
                return True
            return boundary.get("is_natural_break", False)

        return self._chunk_generic(segments, video_id, trigger, capture_priority=True)

    def _chunk_generic(
        self,
        segments: List[Dict[str, Any]],
        video_id: Optional[int],
        trigger,
        capture_priority: bool = False,
    ) -> List[Dict[str, Any]]:
        chunks: List[Dict[str, Any]] = []
        current: List[Dict[str, Any]] = []
        chunk_text = ""
        chunk_start: Optional[float] = None
        chunk_end: Optional[float] = None

        for segment in segments:
            text = segment.get("text", "").strip()
            if not text:
                continue

            if chunk_start is None:
                chunk_start = segment.get("start", 0.0)

            current.append(segment)
            chunk_end = segment.get("end", 0.0)
            chunk_text = self._append_text(chunk_text, text)

            hit_duration = chunk_end - chunk_start >= self.max_chunk_duration
            hit_chars = len(chunk_text) >= self.chunk_size
            hit_max_chars = len(chunk_text) >= self.max_chunk_size
            hit_trigger = trigger(text.rstrip(), segment)
            should_emit = (hit_trigger and len(chunk_text) >= self.min_chunk_size) or hit_chars or hit_duration or hit_max_chars

            if should_emit:
                priority = 0
                if capture_priority:
                    sentence_tuple = (".", "!", "?", "।", "。")
                    if text.endswith(sentence_tuple):
                        priority = 1
                    elif segment.get("boundary", {}).get("is_natural_break"):
                        priority = 2
                    else:
                        priority = 3

                # Create chunk with current segments (including the trigger segment)
                chunks.append(
                    self._create_chunk(
                        current,
                        chunk_text,
                        chunk_start,
                        chunk_end,
                        video_id,
                        len(chunks),
                        chunk_priority=priority,
                    )
                )
                
                segments_before_trigger = current[:-1]  # All segments except the last (trigger) one
                overlap_segments = self._carry_overlap(segments_before_trigger)
                
                # Reset current to only overlap segments (trigger segment excluded)
                current = overlap_segments
                chunk_text = self._segments_text(current)
                chunk_start = current[0].get("start", chunk_end) if current else None

        if chunk_text:
            chunks.append(
                self._create_chunk(
                    current,
                    chunk_text,
                    chunk_start or 0.0,
                    chunk_end or chunk_start or 0.0,
                    video_id,
                    len(chunks),
                )
            )

        return chunks

    def _carry_overlap(self, segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not segments or self.chunk_overlap <= 0:
            return []

        kept: List[Dict[str, Any]] = []
        total = 0
        
        for seg in reversed(segments):
            seg_text = seg.get("text", "").strip()
            if not seg_text:
                continue
                
            seg_length = max(len(seg_text), 1)
            
            if total + seg_length <= self.chunk_overlap or not kept:
                kept.insert(0, seg)
                total += seg_length
            else:
                break
                
        return kept

    @staticmethod
    def _append_text(existing: str, addition: str) -> str:
        return addition if not existing else f"{existing} {addition}"

    @staticmethod
    def _segments_text(segments: List[Dict[str, Any]]) -> str:
        if not segments:
            return ""
        return " ".join(seg.get("text", "").strip() for seg in segments).strip()

    def _create_chunk(
        self,
        segments: List[Dict[str, Any]],
        text: str,
        start_time: float,
        end_time: float,
        video_id: Optional[int],
        chunk_index: int,
        chunk_priority: int = 0,
    ) -> Dict[str, Any]:
        cleaned = text.strip()
        confidences = [s.get("confidence") for s in segments if s.get("confidence") is not None]
        avg_conf = round(sum(confidences) / len(confidences), 4) if confidences else None

        return {
            "chunk_id": str(uuid4()),
            "chunk_index": chunk_index,
            "video_id": video_id,
            "text": cleaned,
            "text_length": len(cleaned),
            "start_time": round(start_time, 2),
            "end_time": round(end_time, 2),
            "duration": round(end_time - start_time, 2),
            "num_segments": len(segments),
            "segment_indices": [s.get("id", idx) for idx, s in enumerate(segments)],
            "avg_confidence": avg_conf,
            "chunk_priority": chunk_priority,
            "strategy": self.strategy,
        }


def chunk_transcript(
    segments: List[Dict[str, Any]],
    video_id: Optional[int] = None,
    strategy: Literal["time", "sentence", "semantic", "hybrid"] = "hybrid",
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
) -> List[Dict[str, Any]]:
    chunker = TranscriptChunker(
        chunk_size=chunk_size or settings.CHUNK_SIZE,
        chunk_overlap=chunk_overlap or settings.CHUNK_OVERLAP,
        strategy=strategy,
        max_chunk_duration=60.0,
    )
    return chunker.chunk_segments(segments, video_id)

