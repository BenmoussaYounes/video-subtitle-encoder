
import cv2
import numpy as np
import math

from utils.encoder_utils import encode_text_as_points
from utils.word_dictionary import WORD_DICTIONARY

# --- Example dialog for a 13s clip ---
dialog = [
    (0, 3, "Hey, did you hear that?"),
    (3, 6, "Yeah, it came from the forest."),
    (6, 9, "We should go check it out."),
    (9, 13, "Alright, stay close behind me."),
]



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
    print(f"📚 Using dictionary with {len(WORD_DICTIONARY)} word patterns")
    print(f"📏 Encoding: Word → Distance Sequence → Point Chain")

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_video, fourcc, fps, (width, height))

    frame_index = 0
    current_text = None  # Track current dialog line
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        current_time = frame_index / fps
        
        # Find which dialog line matches this time
        for start, end, text in dialog:
            if start <= current_time < end:
                current_text = text
                break
        else:
            current_text = None
        
        # Encode the current text (stays same for duration of dialog)
        if current_text:
            frame = encode_text_as_points(frame, current_text)

        out.write(frame)
        frame_index += 1

        if frame_index % 30 == 0:
            print(f"⏱ Frame {frame_index}/{frame_count} - Current: '{current_text}'")

    cap.release()
    out.release()
    print(f"✅ Encoded video saved as: {output_video}")

def visualize_dictionary():
    """Create a visual reference of the distance dictionary."""
    print("\n" + "="*70)
    print("📖 COMPREHENSIVE DISTANCE DICTIONARY")
    print("="*70)
    
    categories = {
        "Articles & Determiners": ["a", "an", "the", "this", "that", "these", "those"],
        "Pronouns": ["i", "you", "he", "she", "it", "we", "they", "me", "him", "her", "us", "them"],
        "Common Verbs": ["am", "is", "are", "was", "were", "be", "been", "have", "has", "had",
                        "do", "does", "did", "will", "would", "can", "could", "should",
                        "go", "come", "came", "get", "got", "make", "made", "know", "see", "hear"],
        "Adjectives": ["good", "bad", "big", "small", "new", "old", "great", "little", "close"],
        "Adverbs": ["very", "really", "just", "now", "then", "here", "there", "always", "never"],
        "Prepositions": ["in", "on", "at", "to", "for", "with", "from", "by", "about", "of"],
        "Conjunctions": ["and", "but", "or", "if", "because", "when", "while"],
        "Question Words": ["what", "who", "which", "whose", "where", "why", "how"],
        "Common Nouns": ["time", "day", "year", "way", "thing", "man", "woman", "place", "world", "forest"],
        "Interjections": ["yes", "no", "ok", "okay", "please", "thanks", "sorry", "hello", "hi", "hey"],
        "Contractions": ["don't", "can't", "won't", "didn't", "isn't", "i'm", "you're", "it's", "i've"],
        "Punctuation": ["?", ".", ",", "!", "'"],
    }
    
    for category, words in categories.items():
        print(f"\n{category}:")
        for word in words:
            if word in WORD_DICTIONARY:
                if word == " ":
                    print(f"  [SPACE] → {WORD_DICTIONARY[word]}")
                else:
                    print(f"  '{word}' → {WORD_DICTIONARY[word]}")
    
    print(f"\n{'='*70}")
    print(f"📊 Total words in dictionary: {len(WORD_DICTIONARY)}")
    print(f"📏 Average pattern length: {sum(len(v) for v in WORD_DICTIONARY.values()) / len(WORD_DICTIONARY):.1f} distances")
    print(f"{'='*70}\n")

def self_test():
    """Test encoding by creating sample frames."""
    print("🧪 Running self-test...\n")
    
    # Test 1: Visualize dictionary
    visualize_dictionary()
    
    # Test 2: Create test image
    frame = 255 * np.ones((400, 1200, 3), dtype=np.uint8)
    test_text = "Hey, did you hear that?"
    
    frame = encode_text_as_points(frame, test_text)
    
    # Add text label
    cv2.putText(frame, f"Encoded: '{test_text}'", (20, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    
    cv2.imwrite("test_encoding.png", frame)
    
    print(f"✅ Test image created: test_encoding.png")
    print(f"📝 Encoded text: '{test_text}'")
    
    # Show distance sequence
    dist_seq = get_distance_sequence(test_text)
    print(f"📊 Distance sequence: {dist_seq}")
    print(f"🔢 Total points: {len(dist_seq) + 1}")

if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Encode text using dictionary-based distance patterns.')
    parser.add_argument('--test', action='store_true', help='Run self-test and show dictionary')
    parser.add_argument('--input', default='video_entree.mp4', help='Input video file')
    parser.add_argument('--output', default='video_encodee.mp4', help='Output video file')
    parser.add_argument('--show-dict', action='store_true', help='Display distance dictionary')
    args = parser.parse_args()
    
    if args.test:
        self_test()
    elif args.show_dict:
        visualize_dictionary()
    else:
        encode_text_in_video(args.input, args.output)
# Encode parameters
START_X = 80
START_Y = 100
BASE_ANGLE = 25  # Degrees for consistent direction

def tokenize_text(text):
    """Split text into words and punctuation, preserving spaces."""
    tokens = []
    current_word = ""
    
    for char in text.lower():
        if char.isalnum():
            current_word += char
        else:
            if current_word:
                tokens.append(current_word)
                current_word = ""
            if char in ["?", ".", ",", "!"]:
                tokens.append(char)
            elif char == " ":
                tokens.append(" ")
    
    if current_word:
        tokens.append(current_word)
    
    return tokens

def get_distance_sequence(text):
    """Convert text to a sequence of distances using the dictionary."""
    tokens = tokenize_text(text)
    distance_sequence = []
    
    for i, token in enumerate(tokens):
        if token in WORD_DICTIONARY:
            distance_sequence.extend(WORD_DICTIONARY[token])
        else:
            # Fallback: encode unknown word character by character
            for char in token:
                # Simple char encoding: use ASCII value scaled
                dist = 25 + (ord(char) % 30)
                distance_sequence.append(dist)
        
        # Add small separator between words (except for punctuation and spaces)
        if i < len(tokens) - 1 and token not in [" ", "?", ".", ",", "!"]:
            distance_sequence.append(18)  # Word separator
    
    return distance_sequence

def encode_text_as_points(frame, text, start_x=START_X, start_y=START_Y):
    """Encode text as a chain of points using dictionary-based distances."""
    h, w, _ = frame.shape
    
    if not text:
        return frame
    
    distance_sequence = get_distance_sequence(text)
    
    if not distance_sequence:
        return frame
    
    # Place starting point
    current_x, current_y = start_x, start_y
    cv2.circle(frame, (current_x, current_y), 3, (0, 0, 0), -1)
    
    # Place subsequent points based on distance sequence
    angle_rad = math.radians(BASE_ANGLE)
    
    for i, distance in enumerate(distance_sequence):
        # Calculate next point position
        next_x = int(current_x + distance * math.cos(angle_rad))
        next_y = int(current_y + distance * math.sin(angle_rad))
        
        # Check bounds
        if 10 <= next_x < w - 10 and 10 <= next_y < h - 10:
            cv2.circle(frame, (next_x, next_y), 3, (0, 0, 0), -1)
            current_x, current_y = next_x, next_y
            
            # Slightly vary angle to create natural-looking chain
            angle_rad += math.radians((i % 3) * 2 - 2)  # Vary ±2 degrees
        else:
            break
    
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
    print(f"📚 Using dictionary with {len(WORD_DICTIONARY)} word patterns")
    print(f"📏 Encoding: Word → Distance Sequence → Point Chain")

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_video, fourcc, fps, (width, height))

    frame_index = 0
    current_text = None  # Track current dialog line
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        current_time = frame_index / fps
        
        # Find which dialog line matches this time
        for start, end, text in dialog:
            if start <= current_time < end:
                current_text = text
                break
        else:
            current_text = None
        
        # Encode the current text (stays same for duration of dialog)
        if current_text:
            frame = encode_text_as_points(frame, current_text)

        out.write(frame)
        frame_index += 1

        if frame_index % 30 == 0:
            print(f"⏱ Frame {frame_index}/{frame_count} - Current: '{current_text}'")

    cap.release()
    out.release()
    print(f"✅ Encoded video saved as: {output_video}")

def visualize_dictionary():
    """Create a visual reference of the distance dictionary."""
    print("\n" + "="*60)
    print("📖 DISTANCE DICTIONARY")
    print("="*60)
    for word, distances in sorted(WORD_DICTIONARY.items()):
        if word == " ":
            print(f"[SPACE] → {distances}")
        else:
            print(f"'{word}' → {distances}")
    print("="*60 + "\n")

def self_test():
    """Test encoding by creating sample frames."""
    print("🧪 Running self-test...\n")
    
    # Test 1: Visualize dictionary
    visualize_dictionary()
    
    # Test 2: Create test image
    frame = 255 * np.ones((400, 1200, 3), dtype=np.uint8)
    test_text = "Hey, did you hear that?"
    
    frame = encode_text_as_points(frame, test_text)
    
    # Add text label
    cv2.putText(frame, f"Encoded: '{test_text}'", (20, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    
    cv2.imwrite("test_encoding.png", frame)
    
    print(f"✅ Test image created: test_encoding.png")
    print(f"📝 Encoded text: '{test_text}'")
    
    # Show distance sequence
    dist_seq = get_distance_sequence(test_text)
    print(f"📊 Distance sequence: {dist_seq}")
    print(f"🔢 Total points: {len(dist_seq) + 1}")

if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Encode text using dictionary-based distance patterns.')
    parser.add_argument('--test', action='store_true', help='Run self-test and show dictionary')
    parser.add_argument('--input', default='video_entree.mp4', help='Input video file')
    parser.add_argument('--output', default='video_encodee.mp4', help='Output video file')
    parser.add_argument('--show-dict', action='store_true', help='Display distance dictionary')
    args = parser.parse_args()
    
    if args.test:
        self_test()
    elif args.show_dict:
        visualize_dictionary()
    else:
        encode_text_in_video(args.input, args.output)