import 'package:flutter/material.dart';

import '../core/app_state.dart';

class FarmerOpsView extends StatefulWidget {
  const FarmerOpsView({super.key});

  @override
  State<FarmerOpsView> createState() => _FarmerOpsViewState();
}

class _FarmerOpsViewState extends State<FarmerOpsView> {
  List<Map<String, dynamic>> _forecasts = [];
  List<Map<String, dynamic>> _pools = [];
  List<Map<String, dynamic>> _readiness = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _load());
  }

  Future<void> _load() async {
    final state = AppScope.of(context);
    if (state.user == null) return;
    setState(() => _loading = true);
    try {
      final res = await Future.wait([
        state.api.get('/forecasts?page_size=25').catchError((_) => []),
        state.api.get('/supply-pools?page_size=25').catchError((_) => []),
        state.api.get('/readiness?page_size=25').catchError((_) => []),
      ]);
      if (!mounted) return;
      setState(() {
        _forecasts = (res[0] is List ? res[0] as List : []).cast<Map<String, dynamic>>();
        _pools = (res[1] is List ? res[1] as List : []).cast<Map<String, dynamic>>();
        _readiness = (res[2] is List ? res[2] as List : []).cast<Map<String, dynamic>>();
      });
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _announceAndConfirmReadiness(String forecastId) async {
    final state = AppScope.of(context);
    final today = DateTime.now().toIso8601String().split('T').first;
    try {
      final created = await state.api.post('/readiness', {
        'forecast_id': forecastId,
        'available_on': today,
      }) as Map<String, dynamic>;
      final rid = created['id']?.toString();
      if (rid != null && rid.isNotEmpty) {
        await state.api.post('/readiness/$rid/confirm', {});
      }
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(state.tr('Confirm Readiness'))),
        );
      }
      await _load();
      await state.loadStorefront();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString())));
      }
    }
  }

  Future<void> _confirmExistingReadiness(String readinessId) async {
    final state = AppScope.of(context);
    try {
      await state.api.post('/readiness/$readinessId/confirm', {});
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(state.tr('Confirm Readiness'))),
        );
      }
      await _load();
      await state.loadStorefront();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString())));
      }
    }
  }

  Future<void> _openRegisterLotSheet(Map<String, dynamic> pool) async {
    final state = AppScope.of(context);
    final grossCtrl = TextEditingController(text: '520');
    final tareCtrl = TextEditingController(text: '20');
    final locCtrl = TextEditingController(text: 'Farm packing shed');
    String grade = 'A';
    bool busy = false;
    String? err;

    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setModal) => Padding(
          padding: EdgeInsets.fromLTRB(20, 20, 20, MediaQuery.of(ctx).viewInsets.bottom + 24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('${state.tr('Register Lot')} (${pool['code'] ?? ''})', style: Theme.of(ctx).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: grossCtrl,
                      keyboardType: const TextInputType.numberWithOptions(decimal: true),
                      decoration: InputDecoration(labelText: state.tr('Gross (kg)')),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: TextField(
                      controller: tareCtrl,
                      keyboardType: const TextInputType.numberWithOptions(decimal: true),
                      decoration: InputDecoration(labelText: state.tr('Tare (kg)')),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(
                    child: DropdownButtonFormField<String>(
                      initialValue: grade,
                      items: const [
                        DropdownMenuItem(value: 'A', child: Text('Grade A')),
                        DropdownMenuItem(value: 'B', child: Text('Grade B')),
                        DropdownMenuItem(value: 'C', child: Text('Grade C')),
                      ],
                      onChanged: (v) => setModal(() => grade = v ?? 'A'),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    flex: 2,
                    child: TextField(controller: locCtrl, decoration: InputDecoration(labelText: state.tr('Location'))),
                  ),
                ],
              ),
              if (err != null) ...[
                const SizedBox(height: 8),
                Text(err!, style: TextStyle(color: Theme.of(ctx).colorScheme.error, fontSize: 12)),
              ],
              const SizedBox(height: 14),
              SizedBox(
                width: double.infinity,
                child: FilledButton(
                  onPressed: busy
                      ? null
                      : () async {
                          setModal(() {
                            busy = true;
                            err = null;
                          });
                          try {
                            final today = DateTime.now().toIso8601String().split('T').first;
                            final created = await state.api.post('/lots/register', {
                              'season_id': pool['season_id'],
                              'harvest_on': today,
                              'grade': grade,
                              'gross': double.tryParse(grossCtrl.text.trim()) ?? 0,
                              'tare': double.tryParse(tareCtrl.text.trim()) ?? 0,
                              'location': locCtrl.text.trim(),
                              'device_ref': 'MOBILE',
                            }) as Map<String, dynamic>;
                            final lotId = created['id']?.toString();
                            if (lotId != null && lotId.isNotEmpty) {
                              await state.api.post('/lots/$lotId/release', {});
                            }
                            if (ctx.mounted) {
                              Navigator.of(ctx).pop();
                              ScaffoldMessenger.of(context).showSnackBar(
                                SnackBar(content: Text('${state.tr('Register Lot')}: ${created['lot_code'] ?? ''}')),
                              );
                            }
                            await _load();
                          } catch (e) {
                            setModal(() {
                              busy = false;
                              err = e.toString();
                            });
                          }
                        },
                  child: Text(busy ? '...' : state.tr('Submit')),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _openNewListingSheet(Map<String, dynamic> pool) async {
    final state = AppScope.of(context);
    final headlineCtrl = TextEditingController(text: 'Fresh Harvest ${pool['code'] ?? ''}');
    final rateCtrl = TextEditingController(text: '1.20');
    final minCtrl = TextEditingController(text: '100');
    final stepCtrl = TextEditingController(text: '50');
    String mode = 'FORWARD';
    String grade = 'A';
    bool busy = false;
    String? err;

    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setModal) => Padding(
          padding: EdgeInsets.fromLTRB(20, 20, 20, MediaQuery.of(ctx).viewInsets.bottom + 24),
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('${state.tr('New Listing')} (${pool['code'] ?? ''})', style: Theme.of(ctx).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
                const SizedBox(height: 12),
                TextField(controller: headlineCtrl, decoration: InputDecoration(labelText: state.tr('Headline'))),
                const SizedBox(height: 10),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: rateCtrl,
                        keyboardType: const TextInputType.numberWithOptions(decimal: true),
                        decoration: InputDecoration(labelText: state.tr('Price per kg (USD)')),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        initialValue: mode,
                        items: const [
                          DropdownMenuItem(value: 'FORWARD', child: Text('FORWARD')),
                          DropdownMenuItem(value: 'READY', child: Text('READY')),
                        ],
                        onChanged: (v) => setModal(() => mode = v ?? 'FORWARD'),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: minCtrl,
                        keyboardType: TextInputType.number,
                        decoration: InputDecoration(labelText: state.tr('Minimum')),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: TextField(
                        controller: stepCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(labelText: 'Step (kg)'),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        initialValue: grade,
                        items: const [
                          DropdownMenuItem(value: 'A', child: Text('Grade A')),
                          DropdownMenuItem(value: 'B', child: Text('Grade B')),
                          DropdownMenuItem(value: 'C', child: Text('Grade C')),
                        ],
                        onChanged: (v) => setModal(() => grade = v ?? 'A'),
                      ),
                    ),
                  ],
                ),
                if (err != null) ...[
                  const SizedBox(height: 8),
                  Text(err!, style: TextStyle(color: Theme.of(ctx).colorScheme.error, fontSize: 12)),
                ],
                const SizedBox(height: 14),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton(
                    onPressed: busy
                        ? null
                        : () async {
                            setModal(() {
                              busy = true;
                              err = null;
                            });
                            try {
                              final expires = DateTime.now().toUtc().add(const Duration(days: 14)).toIso8601String();
                              final created = await state.api.post('/listings', {
                                'pool_id': pool['id'],
                                'headline': headlineCtrl.text.trim(),
                                'mode': mode,
                                'grade': grade,
                                'minimum': double.tryParse(minCtrl.text.trim()) ?? 100,
                                'step': double.tryParse(stepCtrl.text.trim()) ?? 50,
                                'rate': double.tryParse(rateCtrl.text.trim()) ?? 1.2,
                                'currency': 'USD',
                                'expires_at': expires,
                                'terms': {'fulfillment': ['PICKUP']},
                              }) as Map<String, dynamic>;
                              final lid = created['id']?.toString();
                              if (lid != null && lid.isNotEmpty) {
                                await state.api.post('/listings/$lid/publish', {});
                              }
                              if (ctx.mounted) Navigator.of(ctx).pop();
                              await state.loadStorefront();
                              await _load();
                            } catch (e) {
                              setModal(() {
                                busy = false;
                                err = e.toString();
                              });
                            }
                          },
                    child: Text(busy ? '...' : state.tr('Submit')),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    if (_loading) return const Center(child: CircularProgressIndicator());

    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.all(14),
        children: [
          Text(state.tr('Supply Pools'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          if (_pools.isEmpty)
            Card(child: Padding(padding: const EdgeInsets.all(20), child: Center(child: Text(state.tr('No records found')))))
          else
            ..._pools.map(
              (p) => Card(
                margin: const EdgeInsets.only(bottom: 10),
                child: ListTile(
                  title: Text((p['code'] ?? p['id']).toString(), style: const TextStyle(fontWeight: FontWeight.bold)),
                  subtitle: Text('${state.tr('Available')}: ${p['available'] ?? 0} kg · ${p['phase'] ?? ''}'),
                  trailing: Wrap(
                    spacing: 6,
                    children: [
                      OutlinedButton(
                        onPressed: () => _openRegisterLotSheet(p),
                        child: Text(state.tr('Register Lot')),
                      ),
                      FilledButton.tonal(
                        onPressed: () => _openNewListingSheet(p),
                        child: Text(state.tr('New Listing')),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          const SizedBox(height: 16),
          Text(state.tr('Harvest Forecasts'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          if (_forecasts.isEmpty)
            Card(child: Padding(padding: const EdgeInsets.all(20), child: Center(child: Text(state.tr('No records found')))))
          else
            ..._forecasts.map((f) {
              final fid = (f['id'] ?? '').toString();
              final existingReady = _readiness.cast<Map<String, dynamic>?>().firstWhere(
                    (r) => r?['forecast_id']?.toString() == fid && r?['withdrawn_at'] == null,
                    orElse: () => null,
                  );
              final isConfirmed = existingReady != null && existingReady['confirmed_at'] != null;
              return Card(
                margin: const EdgeInsets.only(bottom: 10),
                child: ListTile(
                  title: Text((f['doc_no'] ?? fid).toString(), style: const TextStyle(fontWeight: FontWeight.bold)),
                  subtitle: Text('${f['estimate'] ?? 0} kg · ${f['start_on'] ?? ''} → ${f['end_on'] ?? ''}'),
                  trailing: isConfirmed
                      ? Chip(label: Text(state.tr('READY')))
                      : existingReady != null
                          ? FilledButton(
                              onPressed: () => _confirmExistingReadiness(existingReady['id'].toString()),
                              child: Text(state.tr('Confirm Readiness')),
                            )
                          : (f['status'] == 'PUBLISHED')
                              ? FilledButton.tonal(
                                  onPressed: () => _announceAndConfirmReadiness(fid),
                                  child: Text(state.tr('Announce Readiness')),
                                )
                              : Chip(label: Text((f['status'] ?? '').toString())),
                ),
              );
            }),
        ],
      ),
    );
  }
}
