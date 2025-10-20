import cv2
import numpy as np

# Parameters (must match encoder)
START_X = 40
START_Y = 40
SPACING = 15
Y_SCALE = 2  # Must match encoder

def detect_points(frame):
    """Detects small black points on a frame and returns their coordinates sorted by x."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, 60, 255, cv2.THRESH_BINARY_INV)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    points = []
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        # Detect small dots (adjust size if needed)
        if 1 <= w <= 6 and 1 <= h <= 6:
            # use center of bounding box to match the drawn circle center
            cx = x + w // 2
            cy = y + h // 2
            points.append((cx, cy))
    
    # Sort by x (left-to-right) to maintain character order
    points.sort(key=lambda p: p[0])
    return points

def decode_points_to_text(points):
    """Reconstructs text from point coordinates using the reverse of encoding formula."""
    if not points:
        return ""

    # Group points by their x-position (character index)
    char_positions = {}
    
    for (x, y) in points:
        # Calculate character index from x position
        char_idx = round((x - START_X) / SPACING)
        
        if char_idx < 0:
            continue
            
        # Reverse the encoding formula: y = START_Y + (ord(char) - 32) * Y_SCALE
        # So: ord(char) = (y - START_Y) / Y_SCALE + 32
        ascii_value = round((y - START_Y) / Y_SCALE) + 32
        
        # Ensure it's a valid printable ASCII character
        if 32 <= ascii_value <= 126:
            char_positions[char_idx] = chr(ascii_value)
    
    if not char_positions:
        return ""
    
    # Build the string from the character positions
    max_idx = max(char_positions.keys())
    result = []
    
    for i in range(max_idx + 1):
        if i in char_positions:
            result.append(char_positions[i])
        else:
            result.append(' ')  # Fill gaps with spaces
    
    return ''.join(result).rstrip()

def decode_and_generate_sub_video(input_video, output_video, debug_points=False):
    cap = cv2.VideoCapture(input_video)
    if not cap.isOpened():
        print("❌ Unable to open video.")
        return

    fps = int(cap.get(cv2.CAP_PROP_FPS))
    width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_video, fourcc, fps, (width, height))

    print(f"🎬 Decoding {frame_count} frames at {fps} FPS...")

    for i in range(frame_count):
        ret, frame = cap.read()
        if not ret:
            break

        points = detect_points(frame)
        decoded_text = decode_points_to_text(points) if points else ""

        # Draw debug points if requested
        if debug_points and points:
            for (px, py) in points:
                cv2.circle(frame, (px, py), 4, (0, 0, 255), 1)

        # Overlay decoded text (subtitle) if found
        if decoded_text:
            # Add black background for better readability
            text_size = cv2.getTextSize(decoded_text, cv2.FONT_HERSHEY_SIMPLEX, 1, 2)[0]
            cv2.rectangle(frame, (45, height - 80), 
                         (55 + text_size[0], height - 35), 
                         (0, 0, 0), -1)
            cv2.putText(frame, decoded_text, (50, height - 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2, cv2.LINE_AA)

        out.write(frame)

        if i % 30 == 0:
            print(f"⏱ Frame {i}/{frame_count} processed - Text: '{decoded_text}'")

    cap.release()
    out.release()
    print(f"✅ Decoded video with subtitles saved as: {output_video}")

def _self_test():
    """Create a synthetic frame, encode a string, then decode to verify."""
    frame = 255 * np.ones((300, 640, 3), dtype=np.uint8)
    sample = "Hello World!"
    
    # Encode using the same logic as encoder
    for i, ch in enumerate(sample):
        x = START_X + i * SPACING
        y = START_Y + (ord(ch) - 32) * Y_SCALE
        cv2.circle(frame, (x, y), 2, (0, 0, 0), -1)

    pts = detect_points(frame)
    decoded = decode_points_to_text(pts)
    
    print("="*50)
    print("SELF-TEST")
    print("="*50)
    print(f"Original: '{sample}'")
    print(f"Decoded : '{decoded}'")
    print(f"Match   : {sample == decoded}")
    print("="*50)

if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Decode encoded points in a video and overlay text as subtitles.')
    parser.add_argument('input', nargs='?', help='Input encoded video file (if omitted, run self-test)')
    parser.add_argument('output', nargs='?', help='Output video file to write with subtitles')
    parser.add_argument('--debug-points', action='store_true', help='Draw detected points on frames for debugging')
    args = parser.parse_args()

    if not args.input:
        _self_test()
    else:
        if not args.output:
            print('❗ Please provide an output filename: python decoder.py input.mp4 output.mp4')
        else:
            decode_and_generate_sub_video(args.input, args.output, debug_points=args.debug_points)