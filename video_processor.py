from scene_detector import SceneDetector
from audio_analyzer import AudioAnalyzer
from clip_extractor import ClipExtractor
import logging
import pandas as pd
from config import OUTPUT_DIR, VIRAL_CLIP_TARGET_LENGTH, REEL_WIDTH, REEL_HEIGHT, REEL_MIN_DURATION, REEL_MAX_DURATION
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class VideoProcessor:
    """Main processor to find and extract viral clips"""

    def __init__(self, video_path):
        self.video_path = video_path
        self.scene_detector = SceneDetector(video_path)
        self.audio_analyzer = AudioAnalyzer(video_path)
        self.clip_extractor = None  # Initialize later with transcript
        self.scored_scenes = []

    def process(self):
        """Full processing pipeline"""

        # Step 1: Detect scenes
        logger.info("=" * 50)
        logger.info("STEP 1: Detecting scenes...")
        scenes = self.scene_detector.detect_scenes()

        # Step 2: Transcribe audio
        logger.info("=" * 50)
        logger.info("STEP 2: Transcribing audio...")
        self.audio_analyzer.transcribe()

        # Step 3: Score each scene for viral potential
        logger.info("=" * 50)
        logger.info("STEP 3: Analyzing viral potential...")
        self.scored_scenes = []

        for scene in scenes:
            score = self.audio_analyzer.analyze_viral_potential(
                scene['start_time'],
                scene['end_time']
            )

            text = self.audio_analyzer.get_segment_text(
                scene['start_time'],
                scene['end_time']
            )

            scene_with_score = scene.copy()
            scene_with_score['viral_score'] = score
            scene_with_score['text'] = text

            self.scored_scenes.append(scene_with_score)

        # Sort by viral score
        self.scored_scenes.sort(key=lambda x: x['viral_score'], reverse=True)

        # Log top scenes
        logger.info("\nTop 10 Viral Moments Found:")
        for i, scene in enumerate(self.scored_scenes[:10]):
            logger.info(f"\n{i + 1}. Score: {scene['viral_score']:.1f}")
            logger.info(f"   Time: {scene['start_time']:.1f}s - {scene['end_time']:.1f}s")
            logger.info(f"   Duration: {scene['duration']:.1f}s")
            logger.info(f"   Text: {scene['text'][:100]}...")

        # Save analysis to CSV
        self.save_analysis()

        return self.scored_scenes

    def save_analysis(self):
        """Save scene analysis to CSV"""
        df = pd.DataFrame(self.scored_scenes)
        csv_path = os.path.join(OUTPUT_DIR, 'viral_moments_analysis.csv')
        df.to_csv(csv_path, index=False)
        logger.info(f"\nAnalysis saved to {csv_path}")

    def extract_top_clips(self, num_clips=5):
        """Extract the top N viral clips in Reel format with captions"""
        logger.info("=" * 50)
        logger.info(f"STEP 4: Extracting top {num_clips} Reels with captions...")
        logger.info(f"Target format: 9:16 vertical ({REEL_WIDTH}x{REEL_HEIGHT})")
        logger.info(f"Target duration: {REEL_MIN_DURATION}-{REEL_MAX_DURATION} seconds")

        # Initialize clip extractor with transcript for captions
        from clip_extractor import ClipExtractor
        self.clip_extractor = ClipExtractor(
            self.video_path,
            transcript=self.audio_analyzer.transcript
        )

        top_scenes = self.scored_scenes[:num_clips * 3]
        output_paths = self.clip_extractor.extract_multiple_clips(top_scenes)

        # Limit to requested number
        output_paths = output_paths[:num_clips]

        logger.info("\n" + "=" * 50)
        logger.info("PROCESSING COMPLETE!")
        logger.info(f"Created {len(output_paths)} viral Reels with captions")
        logger.info(f"Format: 9:16 vertical with word-by-word subtitles")
        logger.info(f"Output directory: {OUTPUT_DIR}")

        return output_paths

    def cleanup(self):
        """Clean up resources"""
        self.clip_extractor.close()
