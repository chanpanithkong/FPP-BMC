import 'package:flutter/material.dart';

import 'core/app_state.dart';
import 'core/theme.dart';
import 'screens/main_shell.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const KampuFarmApp());
}

class KampuFarmApp extends StatefulWidget {
  const KampuFarmApp({super.key});

  @override
  State<KampuFarmApp> createState() => _KampuFarmAppState();
}

class _KampuFarmAppState extends State<KampuFarmApp> {
  final AppState _state = AppState();

  @override
  void initState() {
    super.initState();
    _state.bootstrap();
  }

  @override
  void dispose() {
    _state.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AppScope(
      state: _state,
      child: AnimatedBuilder(
        animation: _state,
        builder: (_, __) => MaterialApp(
          title: 'KampuFarm',
          debugShowCheckedModeBanner: false,
          theme: KampuFarmTheme.light(),
          darkTheme: KampuFarmTheme.dark(),
          themeMode: _state.darkMode ? ThemeMode.dark : ThemeMode.light,
          home: const MainShell(),
        ),
      ),
    );
  }
}
