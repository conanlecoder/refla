from video_processor import VideoProcessor
from config import INPUT_DIR, OUTPUT_DIR
import os
import sys
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Main execution function"""

    print("=" * 60)
    print("VIRAL CLIP EXTRACTOR FOR SOCIAL MEDIA")
    print("=" * 60)

    # Get video file
    if len(sys.argv) > 1:
        video_path = sys.argv[1]
    else:
        # List files in input directory
        files = [f for f in os.listdir(INPUT_DIR) if f.endswith(('.mp4', '.mov', '.avi'))]

        if not files:
            print(f"\nNo video files found in {INPUT_DIR}")
            print("Please place your video file in the 'input' folder or provide path as argument")
            print("Usage: python main.py <path_to_video>")
            return

        print(f"\nFound videos in input folder:")
        for i, file in enumerate(files, 1):
            print(f"{i}. {file}")

        choice = input("\nSelect video number (or press Enter for first): ").strip()

        if choice.isdigit() and 1 <= int(choice) <= len(files):
            video_path = os.path.join(INPUT_DIR, files[int(choice) - 1])
        else:
            video_path = os.path.join(INPUT_DIR, files[0])

    if not os.path.exists(video_path):
        print(f"Error: Video file not found: {video_path}")
        return

    print(f"\nProcessing: {video_path}")
    print(f"Output will be saved to: {OUTPUT_DIR}\n")

    # Process video
    processor = VideoProcessor(video_path)

    try:
        # Analyze video
        scored_scenes = processor.process()

        # Extract top clips
        num_clips = input("\nHow many clips to extract? (default: 5): ").strip()
        num_clips = int(num_clips) if num_clips.isdigit() else 5

        output_paths = processor.extract_top_clips(num_clips)

        print("\n" + "=" * 60)
        print("SUCCESS! Viral clips extracted:")
        for path in output_paths:
            print(f"  - {os.path.basename(path)}")
        print("=" * 60)

    except Exception as e:
        logger.error(f"Error processing video: {e}", exc_info=True)
    finally:
        processor.cleanup()


if __name__ == "__main__":
    main()
