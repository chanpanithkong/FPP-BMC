import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import '../core/app_state.dart';

class QrScannerScreen extends StatefulWidget {
  const QrScannerScreen({super.key});

  @override
  State<QrScannerScreen> createState() => _QrScannerScreenState();
}

class _QrScannerScreenState extends State<QrScannerScreen> {
  bool _popped = false;
  final _manualCtrl = TextEditingController();

  bool get _cameraSupported {
    if (kIsWeb) return true;
    return defaultTargetPlatform == TargetPlatform.android ||
        defaultTargetPlatform == TargetPlatform.iOS ||
        defaultTargetPlatform == TargetPlatform.macOS;
  }

  void _returnCode(String raw) {
    if (_popped) return;
    final cleaned = raw.trim().replaceFirst(RegExp(r'^KF:'), '');
    if (cleaned.isEmpty) return;
    _popped = true;
    Navigator.of(context).pop(cleaned);
  }

  @override
  void dispose() {
    _manualCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(state.tr('Scan QR'))),
      body: Column(
        children: [
          if (_cameraSupported)
            Expanded(
              child: MobileScanner(
                onDetect: (capture) {
                  for (final barcode in capture.barcodes) {
                    final value = barcode.rawValue;
                    if (value != null && value.isNotEmpty) {
                      _returnCode(value);
                      break;
                    }
                  }
                },
              ),
            )
          else
            const Expanded(
              child: Center(
                child: Padding(
                  padding: EdgeInsets.all(24),
                  child: Text('Camera QR scanner is available on Android, iOS, macOS, and Web. Enter the lot code below on desktop.'),
                ),
              ),
            ),
          Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _manualCtrl,
                    onSubmitted: _returnCode,
                    decoration: const InputDecoration(hintText: 'LOT-2026-0001'),
                  ),
                ),
                const SizedBox(width: 8),
                FilledButton(
                  onPressed: () => _returnCode(_manualCtrl.text),
                  child: Text(state.tr('Submit')),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
