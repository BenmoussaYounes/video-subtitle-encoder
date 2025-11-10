import 'dart:async';
import 'dart:math' as math;
import 'dart:typed_data';

import 'package:flutter/material.dart';

import 'package:camera/camera.dart';
import 'package:opencv_dart/opencv_dart.dart' as cv;

// This file is a direct port of the working OpenCV-based decoder
// the user provided. It listens to the camera stream, converts
// YUV420 frames to BGR Mat, uses HSV thresholds and contour
// detection to find reference points and data points, and
// decodes binary data into text.

class DecoderScreen extends StatefulWidget {
  final CameraDescription camera;
  const DecoderScreen({super.key, required this.camera});

  @override
  State<DecoderScreen> createState() => _DecoderScreenState();
}

class _DecoderScreenState extends State<DecoderScreen> {
  CameraController? _controller;
  bool _isProcessing = false;
  String _decodedText = '';
  String _debugInfo = '';
  int _frameCount = 0;
  int _processedFrames = 0;

  // Mode debug
  bool _debugMode = true;
  List<cv.Point> _detectedRefPoints = [];
  List<DetectedPoint> _detectedDataPoints = [];

  // Encoder-synced configuration
  // Taille en pixels du ROI extrait autour du point (doit suivre l'encodeur)
  // Réduit pour éviter que les points paraissent trop gros à l'écran.
  final int pointSize = 20;
  final int marginX = 100;
  final int marginY = 150;
  final int spacing = 80;
  final int gridCols = 6;
  final int gridRows = 4;
  // Si true, le décodeur lira les points colonne-par-colonne (encodage vertical).
  // L'utilisateur a indiqué que son encodeur encode verticalement.
  final bool encodeVertical = true;
  // Afficher des petits repères en diagonale pour aider l'alignement (préféré)
  final bool showDiagonalGuide = true;
  // Afficher la grille de gros cercles (ancienne méthode). Désactivé par défaut.
  final bool showGridCircles = false;

  // Throttle: process 1 frame every N
  final int frameSkip = 3;
  int _frameCounter = 0;

  @override
  void initState() {
    super.initState();
    _initializeCamera();
  }

  Future<void> _initializeCamera() async {
    _controller = CameraController(widget.camera, ResolutionPreset.high, enableAudio: false, imageFormatGroup: ImageFormatGroup.yuv420);

    try {
      await _controller!.initialize();
      if (!mounted) return;
      setState(() {});
      await _controller!.startImageStream(_processCameraImage);
    } catch (e) {
      print('Camera init error: $e');
    }
  }

  Future<void> _processCameraImage(CameraImage image) async {
    _frameCounter++;
    if (_frameCounter % frameSkip != 0) return;
    if (_isProcessing) return;
    _isProcessing = true;
    _frameCount++;
    try {
      final mat = _yuv420ToMat(image);
      final result = await _detectAndDecodePoints(mat);
      mat.dispose();
      if (mounted && result.isNotEmpty) {
        setState(() {
          _decodedText = result;
          _processedFrames++;
        });
      }
    } catch (e) {
      print('Process error: $e');
      setState(() {
        _debugInfo = 'Erreur: $e';
      });
    } finally {
      _isProcessing = false;
    }
  }

  cv.Mat _yuv420ToMat(CameraImage image) {
    final int width = image.width;
    final int height = image.height;

    final mat = cv.Mat.create(rows: height, cols: width, type: cv.MatType.CV_8UC3);

    final yPlane = image.planes[0].bytes;
    final uPlane = image.planes[1].bytes;
    final vPlane = image.planes[2].bytes;

    final uvRowStride = image.planes[1].bytesPerRow;
    final uvPixelStride = image.planes[1].bytesPerPixel ?? 1;

    final bytes = Uint8List(width * height * 3);
    int idx = 0;
    for (int y = 0; y < height; y++) {
      for (int x = 0; x < width; x++) {
        final uvIndex = uvPixelStride * (x ~/ 2) + uvRowStride * (y ~/ 2);
        final yIndex = y * width + x;
        final yp = yPlane[yIndex];
        final up = uPlane[uvIndex];
        final vp = vPlane[uvIndex];
        int r = (yp + vp * 1.402 - 179).round().clamp(0, 255);
        int g = (yp - up * 0.344 - vp * 0.714 + 135).round().clamp(0, 255);
        int b = (yp + up * 1.772 - 227).round().clamp(0, 255);
        bytes[idx++] = b;
        bytes[idx++] = g;
        bytes[idx++] = r;
      }
    }

    mat.data.setRange(0, bytes.length, bytes);
    return mat;
  }

  Future<String> _detectAndDecodePoints(cv.Mat frame) async {
    try {
      final hsv = await cv.cvtColor(frame, cv.COLOR_BGR2HSV);
      final refPoints = _detectReferencePoints(hsv);
      if (refPoints.length < 4) {
        setState(() {
          _debugInfo = '⚠️ Réf: ${refPoints.length}/4 - Ajustez position';
          if (_debugMode) {
            _detectedRefPoints = refPoints;
            _detectedDataPoints = [];
          }
        });
        hsv.dispose();
        return '';
      }

      final dataPoints = _detectDataPoints(hsv);
      setState(() {
        _debugInfo = '✅ Réf: ${refPoints.length}/4 | Données: ${dataPoints.length}/${gridCols * gridRows}';
        if (_debugMode) _detectedRefPoints = refPoints;
      });
      hsv.dispose();
      if (dataPoints.length >= 8) {
        return _binaryToText(dataPoints);
      }
      return '';
    } catch (e) {
      print('Detect error: $e');
      return '';
    }
  }

  List<cv.Point> _detectReferencePoints(cv.Mat hsv) {
    final lowerYellow = cv.Mat.fromList(1, 3, cv.MatType.CV_8UC1, [15, 80, 80]);
    final upperYellow = cv.Mat.fromList(1, 3, cv.MatType.CV_8UC1, [45, 255, 255]);
    final mask = cv.inRange(hsv, lowerYellow, upperYellow);
    final result = cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE);
    final contours = result.$1;
    List<cv.Point> points = [];
    for (int i = 0; i < contours.length; i++) {
      final contour = contours[i];
      final area = cv.contourArea(contour);
      if (area > 1000) {
        final rect = cv.boundingRect(contour);
        final cx = rect.x + (rect.width / 2).round();
        final cy = rect.y + (rect.height / 2).round();
        points.add(cv.Point(cx, cy));
      }
    }
    lowerYellow.dispose();
    upperYellow.dispose();
    mask.dispose();
    return points;
  }

  List<String> _detectDataPoints(cv.Mat hsv) {
    List<String> bits = [];
    if (_debugMode) _detectedDataPoints = [];
    if (encodeVertical) {
      // Column-major: for each column, scan rows (encoder encodes verticalement)
      for (int col = 0; col < gridCols; col++) {
        for (int row = 0; row < gridRows; row++) {
          final x = marginX + col * spacing;
          final y = marginY + row * spacing;
          if (x < hsv.cols && y < hsv.rows && x >= 0 && y >= 0) {
            final roi = _extractROI(hsv, x, y, pointSize);
            if (roi != null) {
              final bit = _detectColorAtPoint(roi);
              bits.add(bit);
              if (_debugMode) {
                _detectedDataPoints.add(DetectedPoint(x: x, y: y, value: bit));
              }
              roi.dispose();
            }
          }
        }
      }
    } else {
      // Row-major (legacy)
      for (int row = 0; row < gridRows; row++) {
        for (int col = 0; col < gridCols; col++) {
          final x = marginX + col * spacing;
          final y = marginY + row * spacing;
          if (x < hsv.cols && y < hsv.rows && x >= 0 && y >= 0) {
            final roi = _extractROI(hsv, x, y, pointSize);
            if (roi != null) {
              final bit = _detectColorAtPoint(roi);
              bits.add(bit);
              if (_debugMode) {
                _detectedDataPoints.add(DetectedPoint(x: x, y: y, value: bit));
              }
              roi.dispose();
            }
          }
        }
      }
    }
    return bits;
  }

  cv.Mat? _extractROI(cv.Mat image, int x, int y, int size) {
    try {
      final halfSize = size ~/ 2;
      final x1 = (x - halfSize).clamp(0, image.cols - 1);
      final y1 = (y - halfSize).clamp(0, image.rows - 1);
      final x2 = (x + halfSize).clamp(0, image.cols);
      final y2 = (y + halfSize).clamp(0, image.rows);
      if (x2 - x1 > 0 && y2 - y1 > 0) {
        return image.region(cv.Rect(x1, y1, x2 - x1, y2 - y1));
      }
    } catch (e) {
      print('ROI error: $e');
    }
    return null;
  }

  String _detectColorAtPoint(cv.Mat roi) {
    final mean = cv.mean(roi);
    final h = mean.val1;
    final s = mean.val2;
    if (s < 80) return '?';
    if (h < 20 || h > 160) return '1';
    if (h > 85 && h < 100) return '0';
    return '?';
  }

  String _binaryToText(List<String> bits) {
    String binary = bits.join('').replaceAll('?', '0');
    String text = '';
    for (int i = 0; i < binary.length - 7; i += 8) {
      String byte = binary.substring(i, i + 8);
      int charCode = int.tryParse(byte, radix: 2) ?? 0;
      if (charCode >= 32 && charCode < 127) {
        text += String.fromCharCode(charCode);
      } else if (charCode == 0) {
        break;
      }
    }
    return text.trim();
  }

  @override
  void dispose() {
    _controller?.stopImageStream();
    _controller?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_controller == null || !_controller!.value.isInitialized) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    return Scaffold(
      appBar: AppBar(
        title: const Text('🎥 OpenCV Decoder'),
        backgroundColor: Colors.black87,
        actions: [
          IconButton(
            icon: Icon(_debugMode ? Icons.bug_report : Icons.bug_report_outlined, color: _debugMode ? Colors.yellow : Colors.white),
            onPressed: () {
              setState(() {
                _debugMode = !_debugMode;
                if (!_debugMode) {
                  _detectedRefPoints = [];
                  _detectedDataPoints = [];
                }
              });
            },
            tooltip: 'Mode debug',
          ),
        ],
      ),
      body: Stack(
        children: [
          SizedBox.expand(
            child: FittedBox(
              fit: BoxFit.cover,
              child: SizedBox(width: _controller!.value.previewSize!.height, height: _controller!.value.previewSize!.width, child: CameraPreview(_controller!)),
            ),
          ),
          CustomPaint(
            size: Size.infinite,
            painter: GridPainter(
              marginX: marginX,
              marginY: marginY,
              spacing: spacing,
              gridCols: gridCols,
              gridRows: gridRows,
              pointSize: pointSize,
              showDiagonalGuide: showDiagonalGuide,
              showGridCircles: showGridCircles,
              debugMode: _debugMode,
              detectedRefPoints: _detectedRefPoints,
              detectedDataPoints: _detectedDataPoints,
            ),
          ),
          Positioned(
            bottom: 0,
            left: 0,
            right: 0,
            child: Container(
              decoration: BoxDecoration(
                gradient: LinearGradient(begin: Alignment.topCenter, end: Alignment.bottomCenter, colors: [Colors.transparent, Colors.black87, Colors.black]),
              ),
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Icon(_decodedText.isEmpty ? Icons.search : Icons.check_circle, color: _decodedText.isEmpty ? Colors.orange : Colors.green, size: 20),
                      const SizedBox(width: 8),
                      Text(
                        'TEXTE DÉCODÉ:',
                        style: TextStyle(color: Colors.grey[300], fontSize: 14, fontWeight: FontWeight.w500),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: Colors.black54,
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: _decodedText.isEmpty ? Colors.orange : Colors.green, width: 2),
                    ),
                    child: Text(
                      _decodedText.isEmpty ? 'En attente...' : _decodedText,
                      style: TextStyle(color: Colors.white, fontSize: _decodedText.isEmpty ? 18 : 28, fontWeight: FontWeight.bold, letterSpacing: 2),
                    ),
                  ),
                  const SizedBox(height: 12),
                  Text(
                    _debugInfo,
                    style: TextStyle(color: _debugInfo.contains('✅') ? Colors.green[300] : Colors.orange[300], fontSize: 13, fontWeight: FontWeight.w500),
                  ),
                  const SizedBox(height: 4),
                  Text('Frames: $_frameCount | Traités: $_processedFrames', style: TextStyle(color: Colors.grey[500], fontSize: 11)),
                  if (_debugMode)
                    Padding(
                      padding: const EdgeInsets.only(top: 8),
                      child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                        decoration: BoxDecoration(color: Colors.yellow[700], borderRadius: BorderRadius.circular(4)),
                        child: const Text(
                          '🐛 MODE DEBUG',
                          style: TextStyle(color: Colors.black, fontSize: 12, fontWeight: FontWeight.bold),
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

// Helper classes and painter (duplicated to keep this screen self-contained)
class DetectedPoint {
  final int x;
  final int y;
  final String value;
  DetectedPoint({required this.x, required this.y, required this.value});
}

class GridPainter extends CustomPainter {
  final int marginX;
  final int marginY;
  final int spacing;
  final int gridCols;
  final int gridRows;
  final int pointSize;
  final bool showDiagonalGuide;
  final bool showGridCircles;
  final bool debugMode;
  final List<cv.Point> detectedRefPoints;
  final List<DetectedPoint> detectedDataPoints;

  GridPainter({
    required this.marginX,
    required this.marginY,
    required this.spacing,
    required this.gridCols,
    required this.gridRows,
    this.pointSize = 20,
    this.showDiagonalGuide = false,
    this.showGridCircles = true,
    this.debugMode = false,
    this.detectedRefPoints = const [],
    this.detectedDataPoints = const [],
  });

  @override
  void paint(Canvas canvas, Size size) {
    final gridPaint = Paint()
      ..color = Colors.green.withOpacity(0.3)
      ..strokeWidth = 1.5
      ..style = PaintingStyle.stroke;
    final double gridRadius = pointSize / 2.0;
    if (showGridCircles) {
      for (int row = 0; row < gridRows; row++) {
        for (int col = 0; col < gridCols; col++) {
          final x = marginX + col * spacing;
          final y = marginY + row * spacing;
          canvas.drawCircle(Offset(x.toDouble(), y.toDouble()), gridRadius, gridPaint);
        }
      }
    }

    // Draw diagonal guide points if requested (helps align with encoder diagonal markers)
    if (showDiagonalGuide) {
      final guideRadius = math.max(2.0, pointSize / 3.0);
      final guideFill = Paint()
        ..color = Colors.black.withOpacity(0.9)
        ..style = PaintingStyle.fill;
      final guideStroke = Paint()
        ..color = Colors.white.withOpacity(0.9)
        ..style = PaintingStyle.stroke
        ..strokeWidth = math.max(1.0, guideRadius * 0.25);
      final n = math.min(gridCols, gridRows);
      for (int i = 0; i < n; i++) {
        final x = marginX + i * spacing;
        final y = marginY + i * spacing;
        canvas.drawCircle(Offset(x.toDouble(), y.toDouble()), guideRadius, guideFill);
        canvas.drawCircle(Offset(x.toDouble(), y.toDouble()), guideRadius, guideStroke);
      }
    }

    final refPaint = Paint()
      ..color = Colors.yellow.withOpacity(0.4)
      ..strokeWidth = 3
      ..style = PaintingStyle.stroke;
    const margin = 50.0;
    // Draw fixed corner reference circles only when in debug mode and no
    // reference points have been detected. This avoids a persistent large
    // yellow circle at the top during normal use.
    if (debugMode && detectedRefPoints.isEmpty) {
      final double cornerRadius = math.max(12.0, pointSize.toDouble());
      canvas.drawCircle(const Offset(margin, margin), cornerRadius, refPaint);
      canvas.drawCircle(Offset(size.width - margin, margin), cornerRadius, refPaint);
      canvas.drawCircle(Offset(margin, size.height - margin), cornerRadius, refPaint);
      canvas.drawCircle(Offset(size.width - margin, size.height - margin), cornerRadius, refPaint);
    }

    if (debugMode) {
      final detectedRefPaint = Paint()
        ..color = Colors.yellow
        ..style = PaintingStyle.fill;
      for (final point in detectedRefPoints) {
        canvas.drawCircle(Offset(point.x.toDouble(), point.y.toDouble()), 15, detectedRefPaint);
        canvas.drawCircle(
          Offset(point.x.toDouble(), point.y.toDouble()),
          15,
          Paint()
            ..color = Colors.green
            ..strokeWidth = 4
            ..style = PaintingStyle.stroke,
        );
        final cx = point.x.toDouble();
        final cy = point.y.toDouble();
        canvas.drawLine(
          Offset(cx - 5, cy),
          Offset(cx + 5, cy),
          Paint()
            ..color = Colors.black
            ..strokeWidth = 2,
        );
        canvas.drawLine(
          Offset(cx, cy - 5),
          Offset(cx, cy + 5),
          Paint()
            ..color = Colors.black
            ..strokeWidth = 2,
        );
      }

      final double dataRadius = pointSize / 2.0;
      for (final point in detectedDataPoints) {
        Color color;
        switch (point.value) {
          case '1':
            color = Colors.red;
            break;
          case '0':
            color = Colors.cyan;
            break;
          default:
            color = Colors.grey.withOpacity(0.5);
        }
        canvas.drawCircle(
          Offset(point.x.toDouble(), point.y.toDouble()),
          dataRadius,
          Paint()
            ..color = color
            ..style = PaintingStyle.fill,
        );
        canvas.drawCircle(
          Offset(point.x.toDouble(), point.y.toDouble()),
          dataRadius,
          Paint()
            ..color = Colors.white
            ..strokeWidth = math.max(1, dataRadius * 0.15)
            ..style = PaintingStyle.stroke,
        );
      }
    }
  }

  @override
  bool shouldRepaint(covariant GridPainter oldDelegate) {
    return debugMode != oldDelegate.debugMode ||
        detectedRefPoints != oldDelegate.detectedRefPoints ||
        detectedDataPoints != oldDelegate.detectedDataPoints ||
        pointSize != oldDelegate.pointSize ||
        showDiagonalGuide != oldDelegate.showDiagonalGuide ||
        showGridCircles != oldDelegate.showGridCircles;
  }
}
