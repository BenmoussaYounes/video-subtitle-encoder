import cv2
import numpy as np

# --- Example dialog for a 13s clip ---
dialog = [
    (0, 3, "Hey, did you hear that?"),
    (3, 6, "Yeah, it came from the forest."),
    (6, 9, "We should go check it out."),
    (9, 13, "Alright, stay close behind me."),
]

# Parameters (must match decoder)
START_X = 40
START_Y = 40
SPACING = 15
Y_SCALE = 2  # Scale factor for y-position to spread out vertically

def encode_word_as_points(frame, text, start_x=START_X, start_y=START_Y, spacing=SPACING):
    """Encodes text visually as small black dots on the frame.
    Each character's ASCII value directly determines its y-position."""
    h, w, _ = frame.shape
    for i, char in enumerate(text):
        x = start_x + i * spacing
        # Use the ASCII value directly (scaled for visibility)
        # ASCII 32-126 -> y positions from start_y to start_y + (126-32)*Y_SCALE
        y = start_y + (ord(char) - 32) * Y_SCALE
        
        if 0 <= x < w and 0 <= y < h:
            cv2.circle(frame, (x, y), 2, (0, 0, 0), -1)
    return frame

def encode_text_in_video(input_video="video_entree.mp4", output_video="video_encodee.mp4"):
    cap = cv2.VideoCapture(input_video)
    if not cap.isOpened():
        print("❌ Unable to open video.")
        return

    fps = int(cap.get(cv2.CAP_PROP_FPS))
    width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = frame_count / fps

    print(f"🎬 Duration: {duration:.1f}s, {fps} FPS, {frame_count} frames")

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_video, fourcc, fps, (width, height))

    frame_index = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        current_time = frame_index / fps  # time in seconds
        # find which line of dialog matches this time
        for start, end, text in dialog:
            if start <= current_time < end:
                frame = encode_word_as_points(frame, text)
                break

        out.write(frame)
        frame_index += 1

        if frame_index % 30 == 0:
            print(f"⏱ Processed {frame_index}/{frame_count} frames")

    cap.release()
    out.release()
    print(f"✅ Encoded video saved as: {output_video}")

# --- Run the encoder on your 13s video ---
if __name__ == '__main__':
    encode_text_in_video("video_entree.mp4", "video_encodee.mp4")