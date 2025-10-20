import cv2
import numpy as np
import math

from utils.word_dictionary import WORD_DICTIONARY
from utils.distances import euclidean_distance


# Create reverse lookup: distance pattern -> word
DISTANCE_TO_WORD = {}
for word, pattern in WORD_DICTIONARY.items():
    pattern_key = tuple(pattern)
    DISTANCE_TO_WORD[pattern_key] = word

WORD_SEPARATOR = 18
TOLERANCE = 3.0  # Tolerance for matching distances (pixels)


def detect_points(frame):
    """Detect small black points on frame."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, 60, 255, cv2.THRESH_BINARY_INV)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    points = []
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        if 1 <= w <= 8 and 1 <= h <= 8:
            cx = x + w // 2
            cy = y + h // 2
            points.append((cx, cy))
    
    return points

def order_points_by_chain(points, start_region=(80, 100)):
    """Order points by following the chain from start region."""
    if not points:
        return []
    
    # Find starting point closest to start region
    start = min(points, key=lambda p: euclidean_distance(p, start_region))
    
    ordered = [start]
    remaining = [p for p in points if p != start]
    
    # Build chain by always choosing nearest unvisited point
    while remaining:
        current = ordered[-1]
        nearest = min(remaining, key=lambda p: euclidean_distance(current, p))
        ordered.append(nearest)
        remaining.remove(nearest)
    
    return ordered

def extract_distance_sequence(ordered_points):
    """Extract distances between consecutive points."""
    if len(ordered_points) < 2:
        return []
    
    distances = []
    for i in range(len(ordered_points) - 1):
        dist = euclidean_distance(ordered_points[i], ordered_points[i + 1])
        distances.append(round(dist))
    
    return distances

def match_pattern(distances, start_idx, pattern):
    """Check if pattern matches at start_idx with tolerance."""
    if start_idx + len(pattern) > len(distances):
        return False
    
    for i, expected in enumerate(pattern):
        actual = distances[start_idx + i]
        if abs(actual - expected) > TOLERANCE:
            return False
    
    return True

def decode_distance_sequence(distances):
    """Decode distance sequence back to text using dictionary matching."""
    text_parts = []
    i = 0
    
    while i < len(distances):
        matched = False
        
        # Try to match longest patterns first (3 distances, then 2, then 1)
        for pattern_len in [3, 2, 1]:
            if i + pattern_len > len(distances):
                continue
            
            # Extract pattern
            pattern = tuple(distances[i:i+pattern_len])
            
            # Try to match with tolerance
            for dict_pattern, word in DISTANCE_TO_WORD.items():
                if len(dict_pattern) != pattern_len:
                    continue
                
                # Check if patterns match within tolerance
                if all(abs(pattern[j] - dict_pattern[j]) <= TOLERANCE 
                       for j in range(pattern_len)):
                    text_parts.append(word)
                    i += pattern_len
                    matched = True
                    break
            
            if matched:
                break
        
        # Check for word separator
        if not matched and abs(distances[i] - WORD_SEPARATOR) <= TOLERANCE:
            # Skip separator (space already handled in dictionary)
            i += 1
            matched = True
        
        # If no match found, skip this distance
        if not matched:
            i += 1
    
    # Join text parts
    result = ""
    for part in text_parts:
        if part in ["?", ".", ",", "!"]:
            result = result.rstrip() + part
        elif part == " ":
            result += " "
        else:
            if result and not result.endswith(" ") and result[-1] not in [".", "!", "?"]:
                result += " "
            result += part
    
    return result.strip()

def decode_points_to_text(points):
    """Main decoding function."""
    if len(points) < 2:
        return ""
    
    ordered = order_points_by_chain(points)
    distances = extract_distance_sequence(ordered)
    text = decode_distance_sequence(distances)
    
    return text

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
    print(f"📚 Using dictionary with {len(WORD_DICTIONARY)} patterns")

    frame_index = 0
    last_text = ""  # Cache to avoid redundant processing
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        points = detect_points(frame)
        decoded_text = ""
        
        if len(points) >= 2:
            decoded_text = decode_points_to_text(points)
            last_text = decoded_text

        # Debug visualization
        if debug_points and len(points) >= 2:
            ordered = order_points_by_chain(points)
            distances = extract_distance_sequence(ordered)
            
            # Draw points and connections
            for i, (px, py) in enumerate(ordered):
                color = (0, 0, 255) if i == 0 else (100, 100, 255)
                cv2.circle(frame, (px, py), 5, color, -1)
                cv2.circle(frame, (px, py), 7, (255, 255, 255), 1)
            
            # Draw connecting lines with distance labels
            for i in range(len(ordered) - 1):
                cv2.line(frame, ordered[i], ordered[i + 1], (0, 255, 255), 2)
                
                dist = distances[i]
                mid_x = (ordered[i][0] + ordered[i + 1][0]) // 2
                mid_y = (ordered[i][1] + ordered[i + 1][1]) // 2
                
                # Color-code by distance range
                if abs(dist - WORD_SEPARATOR) <= TOLERANCE:
                    color = (200, 200, 200)  # Gray for separator
                else:
                    color = (0, 255, 0)
                
                cv2.putText(frame, str(dist), (mid_x, mid_y - 5),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

        # Overlay subtitle
        if decoded_text:
            # Background box
            text_size = cv2.getTextSize(decoded_text, cv2.FONT_HERSHEY_DUPLEX, 1.2, 2)[0]
            box_x = 50
            box_y = height - 100
            padding = 15
            
            cv2.rectangle(frame, 
                         (box_x - padding, box_y - text_size[1] - padding), 
                         (box_x + text_size[0] + padding, box_y + padding), 
                         (0, 0, 0), -1)
            
            # Text with outline for better visibility
            cv2.putText(frame, decoded_text, (box_x, box_y),
                        cv2.FONT_HERSHEY_DUPLEX, 1.2, (0, 255, 0), 2, cv2.LINE_AA)

        out.write(frame)
        frame_index += 1

        if frame_index % 30 == 0:
            print(f"⏱ Frame {frame_index}/{frame_count} - Decoded: '{decoded_text}'")

    cap.release()
    out.release()
    print(f"✅ Decoded video saved as: {output_video}")

def self_test():
    """Test decoder with synthetic frame."""
    print("🧪 Running decoder self-test...\n")
    
    frame = 255 * np.ones((400, 1200, 3), dtype=np.uint8)
    test_text = "hey, did you hear that?"
    
    # Manually encode using same logic as encoder
    from encoder import encode_text_as_points
    frame = encode_text_as_points(frame, test_text)
    
    # Decode
    points = detect_points(frame)
    ordered = order_points_by_chain(points)
    distances = extract_distance_sequence(ordered)
    decoded = decode_points_to_text(points)
    
    print("="*60)
    print("DECODER SELF-TEST")
    print("="*60)
    print(f"Original  : '{test_text}'")
    print(f"Decoded   : '{decoded}'")
    print(f"Match     : {test_text.lower() == decoded.lower()}")
    print(f"Points    : {len(points)}")
    print(f"Distances : {distances}")
    print("="*60)

if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Decode dictionary-based distance patterns.')
    parser.add_argument('input', nargs='?', help='Input encoded video')
    parser.add_argument('output', nargs='?', help='Output video with subtitles')
    parser.add_argument('--debug-points', action='store_true', help='Show point chains and distances')
    parser.add_argument('--test', action='store_true', help='Run self-test')
    args = parser.parse_args()

    if args.test or not args.input:
        self_test()
    elif not args.output:
        print('❗ Usage: python decoder.py input.mp4 output.mp4')
    else:
        decode_and_generate_sub_video(args.input, args.output, args.debug_points)