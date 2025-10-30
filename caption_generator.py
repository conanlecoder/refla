from moviepy.editor import ImageClip, CompositeVideoClip
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import logging
from config import REEL_WIDTH, REEL_HEIGHT

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CaptionGenerator:
    """Generate animated captions for video clips using PIL"""

    def __init__(self, fontsize=80, color='white', stroke_color='black', stroke_width=4):
        self.fontsize = fontsize
        self.color = color
        self.stroke_color = stroke_color
        self.stroke_width = stroke_width

        # Try to load a font
        try:
            self.font = ImageFont.truetype("arial.ttf", self.fontsize)
            self.stroke_font = ImageFont.truetype("arial.ttf", self.fontsize)
        except:
            try:
                self.font = ImageFont.truetype("Arial.ttf", self.fontsize)
                self.stroke_font = ImageFont.truetype("Arial.ttf", self.fontsize)
            except:
                # Fallback to default font
                logger.warning("Arial font not found, using default font")
                self.font = ImageFont.load_default()
                self.stroke_font = ImageFont.load_default()

    def create_text_image(self, text, width=REEL_WIDTH - 100, height=200):
        """Create an image with text using PIL"""

        # Create transparent image
        img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Calculate text position (centered)
        bbox = draw.textbbox((0, 0), text, font=self.font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        x = (width - text_width) // 2
        y = (height - text_height) // 2

        # Draw text with stroke (outline)
        for adj_x in range(-self.stroke_width, self.stroke_width + 1):
            for adj_y in range(-self.stroke_width, self.stroke_width + 1):
                draw.text((x + adj_x, y + adj_y), text, font=self.font, fill=self.stroke_color)

        # Draw main text
        draw.text((x, y), text, font=self.font, fill=self.color)

        return np.array(img)

    def create_word_clips(self, words_data, clip_start_time):
        """
        Create ImageClip for each word with timing
        words_data: list of word dictionaries with 'start', 'end', 'word'
        clip_start_time: offset time of the clip in the original video
        """
        text_clips = []

        for word_info in words_data:
            word_text = word_info.get('word', '').strip()
            word_start = word_info.get('start', 0)
            word_end = word_info.get('end', 0)

            if not word_text:
                continue

            # Adjust timing relative to clip start
            relative_start = max(0, word_start - clip_start_time)
            relative_end = max(0, word_end - clip_start_time)
            duration = relative_end - relative_start

            if duration <= 0:
                continue

            try:
                # Create text image with PIL
                text_array = self.create_text_image(word_text)

                # Create ImageClip from the array
                txt_clip = ImageClip(text_array, duration=duration)
                txt_clip = txt_clip.set_start(relative_start)
                txt_clip = txt_clip.set_position(('center', int(REEL_HEIGHT * 0.75)))

                text_clips.append(txt_clip)

            except Exception as e:
                logger.warning(f"Could not create clip for word '{word_text}': {e}")
                continue

        logger.info(f"Created {len(text_clips)} word caption clips")
        return text_clips

    def add_captions_to_clip(self, video_clip, transcript, clip_start_time, clip_end_time):
        """
        Add word-by-word captions to a video clip

        Parameters:
        - video_clip: MoviePy VideoFileClip
        - transcript: Whisper transcript with word timestamps
        - clip_start_time: start time of clip in original video
        - clip_end_time: end time of clip in original video
        """

        if not transcript or 'segments' not in transcript:
            logger.warning("No transcript available for captions")
            return video_clip

        # Extract words within the clip's time range
        words_in_clip = []

        for segment in transcript.get('segments', []):
            for word_info in segment.get('words', []):
                word_start = word_info.get('start', 0)
                word_end = word_info.get('end', 0)

                # Check if word falls within clip time range
                if clip_start_time <= word_start <= clip_end_time:
                    words_in_clip.append(word_info)

        if not words_in_clip:
            logger.warning("No words found in clip time range")
            return video_clip

        logger.info(f"Adding {len(words_in_clip)} words as captions")

        # Create text clips for each word
        text_clips = self.create_word_clips(words_in_clip, clip_start_time)

        if not text_clips:
            logger.warning("No caption clips created")
            return video_clip

        # Composite video with text overlays
        try:
            captioned_clip = CompositeVideoClip([video_clip] + text_clips)
            logger.info("Successfully added captions")
            return captioned_clip
        except Exception as e:
            logger.error(f"Error compositing captions: {e}")
            return video_clip
