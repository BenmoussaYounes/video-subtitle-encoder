import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:mobile_app/features/decoder/ui/decoder_screen.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen(this._cameras, {super.key});

  final List<CameraDescription> _cameras;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Decoder App')),
      body: DecoderScreen(camera: _cameras.first),
    );
  }
}
