import os

# Project paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_DIR = os.path.join(BASE_DIR, 'input')
OUTPUT_DIR = os.path.join(BASE_DIR, 'output')

# Create directories if they don't exist
os.makedirs(INPUT_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Video processing settings
MIN_SCENE_LENGTH = 3.0  # Minimum scene length in seconds
MAX_SCENE_LENGTH = 120.0  # Maximum clip length for social media
VIRAL_CLIP_TARGET_LENGTH = 60.0  # Target: 60 seconds (middle of 30-90 range)

# Reel format settings - UPDATED FOR LONGER CLIPS (30-90s)
REEL_MIN_DURATION = 30  # Minimum 30 seconds
REEL_MAX_DURATION = 80  # Maximum 90 seconds
REEL_ASPECT_RATIO = (9, 16)  # Vertical format for Instagram/TikTok
REEL_WIDTH = 1080  # Standard Reels width
REEL_HEIGHT = 1920  # Standard Reels height

# Scene detection threshold (lower = more sensitive)
SCENE_THRESHOLD = 20.0

# Keywords that indicate potentially viral moments
VIRAL_KEYWORDS = [
    'wow', 'amazing', 'incredible', 'best', 'worst', 'crazy',
    'unbelievable', 'shocked', 'surprise', 'dramatic', 'funny',
    'hilarious', 'emotional', 'deal', 'offer', 'out', 'invest',
    'shark', 'fail', 'success', 'laughter', 'applause'
]

# Emotional intensity indicators
EMOTION_INDICATORS = [
    'laugh', 'cry', 'yell', 'scream', 'cheer', 'boo',
    'gasp', 'applause', 'music', 'dramatic'
]
