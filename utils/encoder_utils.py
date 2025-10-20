import cv2
from utils.word_dictionary import WORD_DICTIONARY
import math

# Encode parameters
START_X = 80
START_Y = 100
BASE_ANGLE = 25  # Degrees for consistent direction

def tokenize_text(text):
    """Split text into words and punctuation, preserving spaces and contractions."""
    tokens = []
    current_word = ""
    
    text_lower = text.lower()
    i = 0
    
    while i < len(text_lower):
        char = text_lower[i]
        
        if char.isalnum() or char == "'":
            current_word += char
            i += 1
        else:
            if current_word:
                tokens.append(current_word)
                current_word = ""
            if char in ["?", ".", ",", "!", "'"]:
                tokens.append(char)
            elif char == " ":
                tokens.append(" ")
            i += 1
    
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
