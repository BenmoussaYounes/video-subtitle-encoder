import 'dart:math' as math;

import 'word_dictionary.dart';

class PointI {
  final int x;
  final int y;
  const PointI(this.x, this.y);
}

double euclideanDistance(PointI a, PointI b) {
  final dx = (b.x - a.x).toDouble();
  final dy = (b.y - a.y).toDouble();
  return math.sqrt(dx * dx + dy * dy);
}

// Detect points by thresholding a grayscale luma array (full resolution)
// luma: bytes length = width*height, values 0..255
List<PointI> detectPointsFromLuma(List<int> luma, int width, int height, {int threshold = 60}) {
  if (luma.length != width * height) return [];

  // Build binary mask: true where pixel is dark (i.e., potential dot)
  final mask = List.generate(height, (_) => List<bool>.filled(width, false));
  for (int y = 0; y < height; y++) {
    final rowBase = y * width;
    for (int x = 0; x < width; x++) {
      mask[y][x] = luma[rowBase + x] < threshold;
    }
  }

  final visited = List.generate(height, (_) => List<bool>.filled(width, false));
  final points = <PointI>[];

  for (int y = 0; y < height; y++) {
    for (int x = 0; x < width; x++) {
      if (!mask[y][x] || visited[y][x]) continue;

      // Flood-fill to collect connected component
      final stack = <(int, int)>[(x, y)];
      visited[y][x] = true;
      int minX = x, maxX = x, minY = y, maxY = y;
      int sumX = 0, sumY = 0, count = 0;

      while (stack.isNotEmpty) {
        final (cx, cy) = stack.removeLast();
        sumX += cx;
        sumY += cy;
        count++;
        if (cx < minX) minX = cx;
        if (cx > maxX) maxX = cx;
        if (cy < minY) minY = cy;
        if (cy > maxY) maxY = cy;

        // 4-neighborhood
        const dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)];
        for (final (dx, dy) in dirs) {
          final nx = cx + dx;
          final ny = cy + dy;
          if (nx < 0 || ny < 0 || nx >= width || ny >= height) continue;
          if (visited[ny][nx]) continue;
          if (!mask[ny][nx]) continue;
          visited[ny][nx] = true;
          stack.add((nx, ny));
        }
      }

      final w = maxX - minX + 1;
      final h = maxY - minY + 1;

      // Keep small components similar to Python (1..8 px)
      if (w >= 1 && w <= 8 && h >= 1 && h <= 8) {
        final cx = (sumX / count).round();
        final cy = (sumY / count).round();
        points.add(PointI(cx, cy));
      }
    }
  }

  return points;
}

List<PointI> orderPointsByChain(List<PointI> points, {PointI startRegion = const PointI(80, 100)}) {
  if (points.isEmpty) return [];
  PointI start = points.first;
  double best = double.infinity;
  for (final p in points) {
    final d = euclideanDistance(p, startRegion);
    if (d < best) {
      best = d;
      start = p;
    }
  }
  final ordered = <PointI>[start];
  final remaining = List<PointI>.from(points)..remove(start);
  while (remaining.isNotEmpty) {
    final current = ordered.last;
    PointI nearest = remaining.first;
    double nd = double.infinity;
    for (final p in remaining) {
      final d = euclideanDistance(current, p);
      if (d < nd) {
        nd = d;
        nearest = p;
      }
    }
    ordered.add(nearest);
    remaining.remove(nearest);
  }
  return ordered;
}

List<int> extractDistanceSequence(List<PointI> ordered) {
  if (ordered.length < 2) return [];
  final distances = <int>[];
  for (int i = 0; i < ordered.length - 1; i++) {
    distances.add(euclideanDistance(ordered[i], ordered[i + 1]).round());
  }
  return distances;
}

String decodeDistanceSequence(List<int> distances) {
  // reverse lookup
  final Map<List<int>, String> map = {};
  for (final e in WORD_DICTIONARY.entries) {
    map[e.value] = e.key;
  }

  final parts = <String>[];
  int i = 0;
  while (i < distances.length) {
    bool matched = false;
    for (final patternLen in [3, 2, 1]) {
      if (i + patternLen > distances.length) continue;
      final seg = distances.sublist(i, i + patternLen);
      // try each dictionary pattern of same length
      for (final entry in WORD_DICTIONARY.entries) {
        if (entry.value.length != patternLen) continue;
        bool ok = true;
        for (int j = 0; j < patternLen; j++) {
          if ((seg[j] - entry.value[j]).abs() > kTolerance) {
            ok = false;
            break;
          }
        }
        if (ok) {
          parts.add(entry.key);
          i += patternLen;
          matched = true;
          break;
        }
      }
      if (matched) break;
    }
    if (!matched) {
      if ((distances[i] - kWordSeparator).abs() <= kTolerance) {
        i += 1; // separator
      } else {
        i += 1; // skip unknown
      }
    }
  }

  // join parts with punctuation rules
  var result = '';
  for (final part in parts) {
    if (part == '?' || part == '.' || part == ',' || part == '!') {
      result = result.trimRight();
      result = result + part;
    } else if (part == ' ') {
      result = result + ' ';
    } else {
      if (result.isNotEmpty) {
        final last = result[result.length - 1];
        if (!result.endsWith(' ') && !['.', '!', '?'].contains(last)) {
          result = result + ' ';
        }
      }
      result = result + part;
    }
  }
  return result.trim();
}

String decodePointsToText(List<PointI> points) {
  if (points.length < 2) return '';
  final ordered = orderPointsByChain(points);
  final distances = extractDistanceSequence(ordered);
  return decodeDistanceSequence(distances);
}
