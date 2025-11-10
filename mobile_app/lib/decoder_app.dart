import 'package:camera/camera.dart';
import 'package:flutter/material.dart';

import 'package:google_fonts/google_fonts.dart';

import 'core/theming/app_color_manager.dart';
import 'features/decoder/ui/decoder_screen.dart';

class DecoderApp extends StatelessWidget {
  const DecoderApp(this._cameras, {super.key});
  final List<CameraDescription> _cameras;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Flutter Demo',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: AppColorManager.primaryBlue),
        textTheme: GoogleFonts.poppinsTextTheme(),
      ),
      home: DecoderScreen(camera: _cameras[0]),
    );
  }
}
