# 17 -- Speech Module (ASR + TTS)

## Overview
The Speech module provides two capabilities:
1. ASR (Automatic Speech Recognition): Whisper converts microphone audio to text
2. TTS (Text-to-Speech): MeloTTS converts AI answer text to audio

---

## ASR: Whisper

### Use Cases
A: YouTube audio transcription (large scale, called from yt_qa.py via thread pool)
B: User microphone transcription (quick, called from speech.py browser recording)

### File: backend/app/ml/speech/whisper_infer.py
Main function: transcribe(audio_path, db, video_id, video_metadata)

### YouTube Transcription Flow
1. _configure_pytorch_threads(): set num_threads = min(cpu_count, 6), enable MKL-DNN
2. _get_device(): "cuda" if GPU else "cpu"
3. Load model: check models/whisper/base.pt, else models/whisper/tiny.pt, else download
4. Check audio duration via soundfile.info()
5. If duration > WHISPER_CHUNK_LENGTH_SECONDS (600s = 10 min):
   - Split audio into 600s chunks with 15s overlap (via ffmpeg)
   - Process each chunk independently
   - Merge: deduplicate overlapping segments by timestamp
6. model.transcribe() with configured params:
   - fp16=False (CPU)
   - beam_size=3 (beam search for better accuracy)
   - temperature=0.0 (deterministic)
   - condition_on_previous_text=True (coherent long transcription)
   - no_speech_threshold=0.6 (filter silence segments)
7. For each segment: save YouTubeTranscript record to DB
8. Update YouTubeVideo: is_transcribed=True, total_segments=N

### Browser Microphone Transcription Flow (speech.py)
1. User records audio in browser (MediaRecorder -> WebM file)
2. POST /api/speech/transcribe with audio file
3. save to temp dir, FFmpeg convert to WAV 16kHz
4. Load Whisper base (or tiny if base not found)
5. model.transcribe() with fast settings: beam_size=1, best_of=1, temperature=0.0
6. Return: {status, text, language, model_used}

### Thread Pool Isolation
YouTube transcription runs in ThreadPoolExecutor with 1 worker:
- _get_transcription_executor(): singleton ThreadPoolExecutor(max_workers=1)
- _transcribe_with_timeout(): submits _run_transcription to executor, awaits with timeout
- Uses asyncio.get_event_loop().run_in_executor() to avoid blocking FastAPI event loop
- Creates separate DB session in the thread (SQLAlchemy sessions are not thread-safe)
- Timeout: WHISPER_TRANSCRIPTION_TIMEOUT (default 3600s = 1 hour)

---

## TTS: MeloTTS

### File: backend/app/ml/speech/tts_melo.py
Class: MeloTTSEngine + get_melo_tts() singleton

### Architecture (VITS)
VITS = Variational Inference with adversarial learning for Text-to-Speech
- Text Encoder: converts input text to hidden representations
- Stochastic Duration Predictor: determines how long each phoneme is spoken
- Posterior Encoder: encodes audio into latent space
- Flow-based Decoder: converts latent to waveform
- Multi-Period Discriminator: adversarial training for natural-sounding output
- End-to-end: text -> waveform directly (no mel spectrogram intermediate)

### Multi-Speaker
Model: VCTK dataset (110 English speakers, various British/American accents)
Each speaker has a speaker embedding that shapes the voice characteristics.
Speaker IDs 0-109 (or however many are in the VCTK model)

### Endpoints

GET /api/speech/speakers
- Loads MeloTTS model (singleton)
- Returns list of available speakers with ids and names

POST /api/speech/synthesize
Body: {text, language, speaker_idx, speed}
1. Validate text (not empty, max 1000 chars)
2. get_melo_tts() -> load singleton MeloTTSEngine
3. tts.synthesize(text, output_path, speaker_id, speed, language)
4. Check file header: MP3 (FF F3/FF FB/ID3) or WAV (RIFF)
5. Return FileResponse (audio file binary)

Frontend:
- Calls speechAPI.synthesize() with {responseType: 'blob'}
- Creates URL.createObjectURL(audioBlob)
- HTML5 Audio element plays the blob URL

---

## Audio Format Pipeline

Browser Audio Capture:
MediaRecorder records in WebM (Opus codec) -> POST to backend

Backend converts:
WebM -> FFmpeg -> WAV 16kHz mono -> Whisper

YouTube audio:
yt-dlp downloads MP3/M4A -> FFmpeg extracts WAV 16kHz -> Whisper

TTS Output:
MeloTTS synthesizes -> saves WAV -> check header -> return as FileResponse

---

## CPU Optimization Settings

For Whisper on CPU:
- torch.set_num_threads(min(cpu_count, 6))
- torch.set_num_interop_threads(min(cpu_count, 6))
- OMP_NUM_THREADS env var set
- MKL_NUM_THREADS env var set
- mkldnn.enabled = True (Intel MKL-DNN acceleration)

For TTS:
- torch.set_num_threads(min(cpu_count, 6)) in speech.py setup
- USE_CPU_OPTIMIZED_MODEL env var controls model selection

---

## Error Handling

Whisper fast path (speech.py):
- Try fast transcription with base/tiny model
- If fails: fallback to whisper_infer.transcribe() (full pipeline)
- Both return same response format

MeloTTS:
- If synthesis fails: HTTP 500 with error detail
- Model loading failure: HTTP 500

Thread pool:
- FutureTimeoutError (concurrent.futures): raised if transcription exceeds timeout
- CancelledError: if server shutting down during transcription

---

## Why Whisper for ASR?
- Open-source (MIT license)
- High accuracy across languages (including Urdu)
- Handles accents, background noise, technical terms
- Runs locally on CPU (base model ~74M params)
- Auto language detection
- Alternative: Google Cloud Speech API (requires internet, has costs)

## Why MeloTTS for TTS?
- Open-source (MIT license), runs locally
- Multi-speaker (110 different voices)
- High quality VITS architecture
- No API costs vs ElevenLabs/OpenAI TTS
- Configurable speed
- Alternative: gTTS (requires Google internet), espeak (robotic quality)
