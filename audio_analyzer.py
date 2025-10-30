import whisper
import logging
from config import VIRAL_KEYWORDS, EMOTION_INDICATORS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AudioAnalyzer:
    """Analyze audio and transcript for viral moments"""

    def __init__(self, video_path):
        self.video_path = video_path
        self.model = None
        self.transcript = None

    def load_model(self, model_size="base"):
        """Load Whisper model for transcription"""
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Loading Whisper {model_size} model on {device.upper()}...")
        self.model = whisper.load_model(model_size, device=device)
        return self.model

    def transcribe(self):
        """Transcribe audio with timestamps"""
        import torch

        if self.model is None:
            self.load_model()

        logger.info("Transcribing audio with GPU acceleration...")
        result = self.model.transcribe(
            self.video_path,
            word_timestamps=True,
            language="en",
            fp16=torch.cuda.is_available()  # Use FP16 only if CUDA is available
        )

        self.transcript = result
        logger.info("Transcription complete")
        return result

    def analyze_viral_potential(self, start_time, end_time):
        """Analyze a segment for viral potential based on transcript"""
        if self.transcript is None:
            return 0

        score = 0
        segment_words = []

        # Extract words in time range
        for segment in self.transcript.get('segments', []):
            for word_info in segment.get('words', []):
                word_start = word_info.get('start', 0)
                word_end = word_info.get('end', 0)
                word = word_info.get('word', '').lower().strip()

                if start_time <= word_start <= end_time:
                    segment_words.append(word)

        # Score based on viral keywords
        segment_text = ' '.join(segment_words)

        for keyword in VIRAL_KEYWORDS:
            if keyword in segment_text:
                score += 2

        for indicator in EMOTION_INDICATORS:
            if indicator in segment_text:
                score += 3

        # Bonus for question marks (engaging content)
        score += segment_text.count('?') * 1.5

        # Bonus for exclamation (excitement)
        score += segment_text.count('!') * 2

        return score

    def get_segment_text(self, start_time, end_time):
        """Get transcript text for a specific time range"""
        if self.transcript is None:
            return ""

        words = []
        for segment in self.transcript.get('segments', []):
            for word_info in segment.get('words', []):
                word_start = word_info.get('start', 0)
                word = word_info.get('word', '').strip()

                if start_time <= word_start <= end_time:
                    words.append(word)

        return ' '.join(words)
