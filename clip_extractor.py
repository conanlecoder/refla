from moviepy.editor import VideoFileClip
import os
from config import OUTPUT_DIR, REEL_WIDTH, REEL_HEIGHT, REEL_MIN_DURATION, REEL_MAX_DURATION
import logging
from caption_generator import CaptionGenerator



logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ClipExtractor:
    """Extract and save video clips in Reel format"""

    def __init__(self, video_path, transcript=None):
        self.video_path = video_path
        self.video = VideoFileClip(video_path)
        self.video_duration = self.video.duration
        self.transcript = transcript  # Store transcript for captions
        self.caption_generator = CaptionGenerator()

    def convert_to_reel_format(self, clip):
        """Convert horizontal clip to vertical 9:16 Reel format"""

        original_width, original_height = clip.size
        target_aspect = REEL_WIDTH / REEL_HEIGHT  # 9/16
        current_aspect = original_width / original_height

        logger.info(f"Converting to Reel format (9:16 - {REEL_WIDTH}x{REEL_HEIGHT})...")

        # Calculate crop dimensions to get 9:16 aspect ratio
        if current_aspect > target_aspect:
            # Video is too wide, crop width (center crop)
            crop_width = int(original_height * target_aspect)
            x1 = (original_width - crop_width) // 2
            x2 = x1 + crop_width
            y1 = 0
            y2 = original_height

            cropped = clip.crop(x1=x1, y1=y1, x2=x2, y2=y2)
        else:
            # Video is too tall, crop height (center crop)
            crop_height = int(original_width / target_aspect)
            y1 = (original_height - crop_height) // 2
            y2 = y1 + crop_height
            x1 = 0
            x2 = original_width

            cropped = clip.crop(x1=x1, y1=y1, x2=x2, y2=y2)

        # Resize to target Reel dimensions
        resized = cropped.resize((REEL_WIDTH, REEL_HEIGHT))

        return resized

    def create_smart_clips(self, scenes, num_clips=5):
        """Create viral clips by smartly combining high-scoring scenes"""
        if not scenes:
            return []

        # Sort scenes by start time
        sorted_scenes = sorted(scenes, key=lambda x: x['start_time'])

        logger.info(f"Creating {num_clips} smart Reels from {len(sorted_scenes)} scenes...")
        logger.info(f"Target duration: {REEL_MIN_DURATION}-{REEL_MAX_DURATION} seconds")

        # Strategy: Find high-density viral regions
        viral_regions = []

        for i in range(len(sorted_scenes)):
            region_start = sorted_scenes[i]['start_time']
            region_end = sorted_scenes[i]['end_time']
            region_score = sorted_scenes[i].get('viral_score', 0)

            # Look ahead and merge nearby high-scoring scenes
            j = i + 1
            while j < len(sorted_scenes):
                next_start = sorted_scenes[j]['start_time']
                next_end = sorted_scenes[j]['end_time']
                gap = next_start - region_end

                # Allow longer gaps (up to 20 seconds) for 30-90s clips
                if gap < 20.0 and (region_end - region_start) < REEL_MAX_DURATION:
                    region_end = next_end
                    region_score += sorted_scenes[j].get('viral_score', 0)
                    j += 1
                else:
                    break

            # Calculate density (score per second)
            duration = region_end - region_start
            density = region_score / max(duration, 1)

            viral_regions.append({
                'start_time': region_start,
                'end_time': region_end,
                'score': region_score,
                'density': density,
                'duration': duration
            })

        # Remove duplicate/overlapping regions
        unique_regions = []
        for region in viral_regions:
            is_duplicate = False
            for existing in unique_regions:
                # Check if regions overlap significantly
                overlap_start = max(region['start_time'], existing['start_time'])
                overlap_end = min(region['end_time'], existing['end_time'])
                overlap = max(0, overlap_end - overlap_start)

                if overlap > 15:  # More than 15 seconds overlap for longer clips
                    is_duplicate = True
                    # Keep the one with higher score
                    if region['score'] > existing['score']:
                        unique_regions.remove(existing)
                        unique_regions.append(region)
                    break

            if not is_duplicate:
                unique_regions.append(region)

        # Sort by score
        unique_regions.sort(key=lambda x: x['score'], reverse=True)

        # Process top regions into clips
        final_clips = []
        for region in unique_regions[:num_clips * 2]:
            duration = region['duration']

            # Extend short clips to minimum duration (30s)
            if duration < REEL_MIN_DURATION:
                center = (region['start_time'] + region['end_time']) / 2
                half_duration = REEL_MIN_DURATION / 2

                new_start = max(0, center - half_duration)
                new_end = min(self.video_duration, center + half_duration)

                # If we hit boundary, extend the other direction
                if new_end - new_start < REEL_MIN_DURATION:
                    if new_start == 0:
                        new_end = min(self.video_duration, REEL_MIN_DURATION)
                    else:
                        new_start = max(0, self.video_duration - REEL_MIN_DURATION)

                region['start_time'] = new_start
                region['end_time'] = new_end
                region['duration'] = new_end - new_start

            # Trim clips longer than 90s
            elif duration > REEL_MAX_DURATION:
                # Keep the highest-scoring portion
                region['end_time'] = region['start_time'] + REEL_MAX_DURATION
                region['duration'] = REEL_MAX_DURATION

            # Only add clips that meet duration requirements (30-90s)
            if REEL_MIN_DURATION <= region['duration'] <= REEL_MAX_DURATION:
                final_clips.append(region)

        logger.info(f"Created {len(final_clips)} Reel-ready clips:")
        for idx, clip in enumerate(final_clips[:num_clips]):
            logger.info(
                f"  Reel {idx + 1}: {clip['duration']:.1f}s at {clip['start_time']:.1f}s (score: {clip['score']:.1f})")

        return final_clips[:num_clips]

    def extract_clip(self, start_time, end_time, output_name, convert_to_reel=True, add_captions=True):
        """Extract a single clip from the video with optional captions"""

        duration = end_time - start_time
        logger.info(f"Extracting clip: {start_time:.2f}s to {end_time:.2f}s ({duration:.1f}s)")

        try:
            # Try different subclip methods
            if hasattr(self.video, 'subclip'):
                clip = self.video.subclip(start_time, end_time)
            elif hasattr(self.video, 'subclipped'):
                clip = self.video.subclipped(start_time, end_time)
            else:
                raise AttributeError("Video object has no subclip method")
        except Exception as e:
            logger.error(f"Failed to create subclip: {e}")
            raise

        # Convert to Reel format (9:16 vertical)
        if convert_to_reel:
            clip = self.convert_to_reel_format(clip)

        # Add captions if requested and transcript available
        if add_captions and self.transcript:
            logger.info("Adding word-by-word captions...")
            clip = self.caption_generator.add_captions_to_clip(
                clip,
                self.transcript,
                start_time,
                end_time
            )

        output_path = os.path.join(OUTPUT_DIR, output_name)

        # Write video file
        logger.info("Writing video file (this may take a while)...")
        clip.write_videofile(
            output_path,
            codec='libx264',
            audio_codec='aac',
            temp_audiofile='temp-audio.m4a',
            remove_temp=True,
            preset='medium',
            fps=30,
            threads=4,
            logger=None
        )

        clip.close()
        logger.info(f"✓ Saved Reel with captions: {output_name}")
        return output_path

    def extract_multiple_clips(self, clip_info_list):
        """Extract multiple clips in Reel format with captions"""
        output_paths = []

        # Use smart clip creation
        logger.info("Creating viral Reels with smart scene combination...")
        smart_clips = self.create_smart_clips(clip_info_list, num_clips=len(clip_info_list))

        if not smart_clips:
            logger.warning("No clips created! Trying with relaxed constraints...")
            # Fallback
            for i, scene in enumerate(clip_info_list[:5]):
                start = max(0, scene['start_time'] - 7)
                end = min(self.video_duration, scene['end_time'] + 7)
                smart_clips.append({
                    'start_time': start,
                    'end_time': end,
                    'score': scene.get('viral_score', 0),
                    'duration': end - start
                })

        for i, clip_info in enumerate(smart_clips):
            start = clip_info['start_time']
            end = clip_info['end_time']
            score = clip_info.get('score', 0)
            duration = clip_info['duration']

            output_name = f"reel_{i + 1}_score{score:.0f}_{duration:.0f}s.mp4"

            try:
                path = self.extract_clip(
                    start, end, output_name,
                    convert_to_reel=True,
                    add_captions=True  # Enable captions
                )
                output_paths.append(path)
            except Exception as e:
                logger.error(f"Error extracting clip {i + 1}: {e}")
                continue

        return output_paths

    def close(self):
        """Close video file"""
        self.video.close()
