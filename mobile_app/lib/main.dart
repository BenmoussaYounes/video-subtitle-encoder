import 'package:flutter/material.dart';

import 'package:camera/camera.dart';

import 'decoder_app.dart';

late List<CameraDescription> _cameras;

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  _cameras = await availableCameras();

  runApp(DecoderApp(_cameras));
}
