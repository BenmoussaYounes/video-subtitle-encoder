import 'dart:async';
import 'dart:typed_data';

import 'package:camera/camera.dart';

import 'decoder_core.dart';

class CameraDecoderService {
  final CameraController controller;
  CameraDecoderService(this.controller);

  final _decodedTextCtrl = StreamController<String>.broadcast();
  Stream<String> get decodedTextStream => _decodedTextCtrl.stream;

  bool _processing = false;
  int _frameCount = 0;
  bool _enabled = false;

  void setEnabled(bool v) => _enabled = v;

  Future<void> start() async {
    if (!controller.value.isStreamingImages) {
      await controller.startImageStream(_onImage);
    }
  }

  Future<void> stop() async {
    if (controller.value.isStreamingImages) {
      await controller.stopImageStream();
    }
    await _decodedTextCtrl.close();
  }

  void _onImage(CameraImage image) async {
    _frameCount++;
    if (!_enabled) return;
    if (_processing) return;
    // Simple throttling: process every 6th frame
    if (_frameCount % 6 != 0) return;
    _processing = true;
    try {
      if (image.format.group != ImageFormatGroup.yuv420) return;
      final width = image.width;
      final height = image.height;
      final yPlane = image.planes[0];
      final Uint8List yBytes = yPlane.bytes;

      // Compact rows if needed
      List<int> luma;
      if (yPlane.bytesPerRow == width) {
        luma = yBytes;
      } else {
        final out = Uint8List(width * height);
        int dst = 0;
        int src = 0;
        for (int r = 0; r < height; r++) {
          out.setRange(dst, dst + width, yBytes.sublist(src, src + width));
          dst += width;
          src += yPlane.bytesPerRow;
        }
        luma = out;
      }

      final points = detectPointsFromLuma(luma, width, height, threshold: 60);
      if (points.length >= 2) {
        final text = decodePointsToText(points);
        if (text.isNotEmpty) {
          _decodedTextCtrl.add(text);
        }
      }
    } catch (e) {
      // ignore
    } finally {
      _processing = false;
    }
  }
}
