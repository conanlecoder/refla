from scenedetect import open_video, SceneManager, ContentDetector
from config import SCENE_THRESHOLD, MIN_SCENE_LENGTH
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SceneDetector:
    """Detect scenes in video using PySceneDetect"""

    def __init__(self, video_path, threshold=SCENE_THRESHOLD):
        self.video_path = video_path
        self.threshold = threshold
        self.scenes = []

    def detect_scenes(self):
        """Detect all scene changes in the video"""
        logger.info(f"Detecting scenes in {self.video_path}...")

        video = open_video(self.video_path)
        scene_manager = SceneManager()
        scene_manager.add_detector(ContentDetector(threshold=self.threshold))

        # Detect scenes
        scene_manager.detect_scenes(video, show_progress=True)
        scene_list = scene_manager.get_scene_list()

        # Convert to our format
        self.scenes = []
        for i, (start, end) in enumerate(scene_list):
            scene_info = {
                'id': i,
                'start_time': start.get_seconds(),
                'end_time': end.get_seconds(),
                'duration': end.get_seconds() - start.get_seconds(),
                'start_frame': start.frame_num,
                'end_frame': end.frame_num
            }

            # Filter out very short scenes
            if scene_info['duration'] >= MIN_SCENE_LENGTH:
                self.scenes.append(scene_info)

        logger.info(f"Detected {len(self.scenes)} scenes")
        return self.scenes

    def get_scenes(self):
        """Return detected scenes"""
        return self.scenes
