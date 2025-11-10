import 'package:flutter/material.dart';

import 'package:google_fonts/google_fonts.dart';
import 'package:mobile_app/core/theming/app_color_manager.dart';

class TextStyles {
  TextStyles._();

  // PrimaryBlue
  static TextStyle primaryBlueFont26W700 = GoogleFonts.poppins(fontSize: 26, fontWeight: FontWeight.w700, color: AppColorManager.primaryBlue, height: 1.25);
  static TextStyle primaryBlueFont20W600 = GoogleFonts.poppins(fontSize: 20, fontWeight: FontWeight.w600, color: AppColorManager.primaryBlue, height: 1.3);
  static TextStyle primaryBlueFont16W400 = GoogleFonts.poppins(fontSize: 16, fontWeight: FontWeight.w400, color: AppColorManager.primaryBlue, height: 1.4);
  static TextStyle primaryBlueFont12W400 = GoogleFonts.poppins(fontSize: 12, fontWeight: FontWeight.w400, color: AppColorManager.primaryBlue.withValues(alpha: 0.75), height: 1.2);
  static TextStyle primaryBlueFont15W600 = GoogleFonts.poppins(fontSize: 15, fontWeight: FontWeight.w600, color: AppColorManager.primaryBlue);

  // White variants (useful on dark AppBar / Drawer backgrounds)
  static TextStyle primaryBlueFont26W700White = GoogleFonts.poppins(fontSize: 26, fontWeight: FontWeight.w700, color: Colors.white, height: 1.25);
  static TextStyle primaryBlueFont20W600White = GoogleFonts.poppins(fontSize: 20, fontWeight: FontWeight.w600, color: Colors.white, height: 1.3);
  static TextStyle primaryBlueFont12W400White = GoogleFonts.poppins(fontSize: 12, fontWeight: FontWeight.w400, color: Colors.white.withOpacity(0.9), height: 1.2);
}
