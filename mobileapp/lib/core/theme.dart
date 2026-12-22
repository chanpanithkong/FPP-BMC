import 'package:flutter/material.dart';

class KfColors {
  static const Color emerald = Color(0xFF146C53);
  static const Color emeraldDark = Color(0xFF0E4D3B);
  static const Color emeraldLight = Color(0xFF4BB896);
  static const Color harvestGold = Color(0xFFD99B26);
  static const Color warmSurface = Color(0xFFF6F7F4);
  static const Color borderLight = Color(0xFFE4E8E1);
  static const Color borderDark = Color(0xFF28342F);

  static Color statusFg(String status) {
    switch (status.toUpperCase()) {
      case 'AVAILABLE':
      case 'SETTLED':
      case 'DELIVERED':
      case 'COMPLETED':
      case 'APPROVED':
      case 'ACTIVE':
      case 'VERIFIED':
      case 'PASS':
        return const Color(0xFF146C53);
      case 'READY':
      case 'CONFIRMED':
      case 'DISPATCHED':
      case 'ISSUED':
      case 'SIGNED':
        return const Color(0xFF1A65A3);
      case 'GROWING':
      case 'HELD':
      case 'SUBMITTED':
      case 'PLANNED':
      case 'PENDING':
      case 'OPEN':
        return const Color(0xFFB36B00);
      case 'FAILED':
      case 'REJECTED':
      case 'CANCELLED':
      case 'EXPIRED':
      case 'RETURNED':
      case 'FAIL':
        return const Color(0xFFC2362B);
      default:
        return const Color(0xFF5A6560);
    }
  }

  static Color statusBg(String status, bool dark) {
    final fg = statusFg(status);
    return fg.withValues(alpha: dark ? 0.22 : 0.11);
  }

  static Color cropColor(String cropName) {
    final lower = cropName.toLowerCase();
    if (lower.contains('mango')) return const Color(0xFFE08E1B);
    if (lower.contains('rice')) return const Color(0xFF2E8555);
    if (lower.contains('durian')) return const Color(0xFF6B8E23);
    if (lower.contains('pepper')) return const Color(0xFF6D4C41);
    return emerald;
  }

  static IconData cropIcon(String cropName) {
    final lower = cropName.toLowerCase();
    if (lower.contains('rice')) return Icons.grass;
    if (lower.contains('pepper')) return Icons.grain;
    if (lower.contains('durian')) return Icons.spa;
    return Icons.eco;
  }
}

class KampuFarmTheme {
  static const List<String> _khmerFallback = [
    'Kantumruy Pro',
    'Noto Sans Khmer',
    'Khmer OS',
    'Leelawadee UI',
    'Noto Sans SC',
  ];

  static TextTheme _buildTextTheme(TextTheme base) {
    return base.apply(fontFamilyFallback: _khmerFallback).copyWith(
          headlineSmall: base.headlineSmall?.copyWith(fontWeight: FontWeight.w800, letterSpacing: -0.4),
          titleLarge: base.titleLarge?.copyWith(fontWeight: FontWeight.w700, letterSpacing: -0.3),
          titleMedium: base.titleMedium?.copyWith(fontWeight: FontWeight.w700, letterSpacing: -0.2),
        );
  }

  static ThemeData light() {
    final scheme = ColorScheme.fromSeed(
      seedColor: KfColors.emerald,
      primary: KfColors.emerald,
      secondary: KfColors.harvestGold,
      brightness: Brightness.light,
      surface: Colors.white,
    );
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      textTheme: _buildTextTheme(ThemeData.light().textTheme),
      scaffoldBackgroundColor: KfColors.warmSurface,
      appBarTheme: const AppBarTheme(
        backgroundColor: Colors.white,
        foregroundColor: Color(0xFF18221F),
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        scrolledUnderElevation: 0.5,
        centerTitle: false,
        titleTextStyle: TextStyle(
          fontSize: 17,
          fontWeight: FontWeight.w700,
          color: Color(0xFF18221F),
          letterSpacing: -0.2,
          fontFamilyFallback: _khmerFallback,
        ),
      ),
      cardTheme: CardThemeData(
        color: Colors.white,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(18),
          side: const BorderSide(color: KfColors.borderLight),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 11),
          textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          side: const BorderSide(color: KfColors.borderLight, width: 1.2),
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
          textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Colors.white,
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 13),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: KfColors.borderLight),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: KfColors.borderLight),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: KfColors.emerald, width: 1.6),
        ),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: Colors.white,
        surfaceTintColor: Colors.transparent,
        indicatorColor: KfColors.emerald.withValues(alpha: 0.13),
        height: 68,
        labelTextStyle: WidgetStateProperty.resolveWith(
          (states) => TextStyle(
            fontSize: 11.5,
            fontWeight: states.contains(WidgetState.selected) ? FontWeight.w700 : FontWeight.w500,
            color: states.contains(WidgetState.selected) ? KfColors.emerald : const Color(0xFF5D6863),
            fontFamilyFallback: _khmerFallback,
          ),
        ),
      ),
      bottomSheetTheme: const BottomSheetThemeData(
        backgroundColor: Colors.white,
        surfaceTintColor: Colors.transparent,
        showDragHandle: true,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
      ),
      dividerTheme: const DividerThemeData(color: KfColors.borderLight, thickness: 1),
    );
  }

  static ThemeData dark() {
    final scheme = ColorScheme.fromSeed(
      seedColor: KfColors.emeraldLight,
      primary: KfColors.emeraldLight,
      secondary: const Color(0xFFE5B552),
      brightness: Brightness.dark,
      surface: const Color(0xFF151E1B),
    );
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      textTheme: _buildTextTheme(ThemeData.dark().textTheme),
      scaffoldBackgroundColor: const Color(0xFF0E1412),
      appBarTheme: const AppBarTheme(
        backgroundColor: Color(0xFF151E1B),
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        scrolledUnderElevation: 0.5,
        centerTitle: false,
      ),
      cardTheme: CardThemeData(
        color: const Color(0xFF17221E),
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(18),
          side: const BorderSide(color: KfColors.borderDark),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 11),
          textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          side: const BorderSide(color: KfColors.borderDark, width: 1.2),
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
          textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: const Color(0xFF17221E),
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 13),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: KfColors.borderDark),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: KfColors.borderDark),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: KfColors.emeraldLight, width: 1.6),
        ),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: const Color(0xFF151E1B),
        surfaceTintColor: Colors.transparent,
        indicatorColor: KfColors.emeraldLight.withValues(alpha: 0.18),
        height: 68,
      ),
      bottomSheetTheme: const BottomSheetThemeData(
        backgroundColor: Color(0xFF17221E),
        surfaceTintColor: Colors.transparent,
        showDragHandle: true,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
      ),
      dividerTheme: const DividerThemeData(color: KfColors.borderDark, thickness: 1),
    );
  }
}
