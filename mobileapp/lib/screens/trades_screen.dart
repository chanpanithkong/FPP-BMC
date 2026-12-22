import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../core/app_state.dart';
import '../core/i18n.dart';
import '../widgets/kf_widgets.dart';
import 'farmer_screen.dart';
import 'inspector_screen.dart';
import 'login_screen.dart';
import 'qr_scanner_screen.dart';

class TradesScreen extends StatefulWidget {
  const TradesScreen({super.key});

  @override
  State<TradesScreen> createState() => _TradesScreenState();
}

class _TradesScreenState extends State<TradesScreen> with SingleTickerProviderStateMixin {
  late final TabController _tabs;
  List<Map<String, dynamic>> _reservations = [];
  List<Map<String, dynamic>> _orders = [];
  List<Map<String, dynamic>> _offers = [];
  List<Map<String, dynamic>> _agreements = [];
  List<Map<String, dynamic>> _invoices = [];
  List<Map<String, dynamic>> _shipments = [];
  List<Map<String, dynamic>> _proofs = [];
  bool _loading = false;
  final _lotCtrl = TextEditingController();
  Map<String, dynamic>? _trace;
  String? _traceError;

  @override
  void initState() {
    super.initState();
    _tabs = TabController(length: 9, vsync: this);
    WidgetsBinding.instance.addPostFrameCallback((_) => _load());
  }

  @override
  void dispose() {
    _tabs.dispose();
    _lotCtrl.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    final state = AppScope.of(context);
    if (state.user == null) return;
    setState(() => _loading = true);
    try {
      final results = await Future.wait([
        state.api.get('/reservations?page_size=25').catchError((_) => []),
        state.api.get('/orders?page_size=25').catchError((_) => []),
        state.api.get('/offers?page_size=25').catchError((_) => []),
        state.api.get('/agreements?page_size=25').catchError((_) => []),
        state.api.get('/invoices?page_size=25').catchError((_) => []),
        state.api.get('/shipments?page_size=25').catchError((_) => []),
        state.api.get('/proofs?page_size=25').catchError((_) => []),
      ]);
      if (!mounted) return;
      setState(() {
        _reservations = (results[0] is List ? results[0] as List : []).cast<Map<String, dynamic>>();
        _orders = (results[1] is List ? results[1] as List : []).cast<Map<String, dynamic>>();
        _offers = (results[2] is List ? results[2] as List : []).cast<Map<String, dynamic>>();
        _agreements = (results[3] is List ? results[3] as List : []).cast<Map<String, dynamic>>();
        _invoices = (results[4] is List ? results[4] as List : []).cast<Map<String, dynamic>>();
        _shipments = (results[5] is List ? results[5] as List : []).cast<Map<String, dynamic>>();
        _proofs = (results[6] is List ? results[6] as List : []).cast<Map<String, dynamic>>();
      });
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _convertHoldToOrder(String reservationId) async {
    final state = AppScope.of(context);
    try {
      final created = await state.api.post('/orders', {'reservation_id': reservationId}) as Map<String, dynamic>;
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('${state.tr('Create Order')}: ${created['doc_no'] ?? ''}')),
        );
      }
      await _load();
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString())));
    }
  }

  Future<void> _acceptOffer(Map<String, dynamic> offer) async {
    final state = AppScope.of(context);
    try {
      await state.api.post('/offers/${offer['id']}/accept', {});
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('${state.tr('Accept')}: ${offer['doc_no'] ?? ''}')));
      }
      await _load();
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString())));
    }
  }

  Future<void> _signAgreement(Map<String, dynamic> ag) async {
    final state = AppScope.of(context);
    try {
      await state.api.post('/acceptances/record', {
        'agreement_id': ag['id'],
        'digest': ag['digest'],
        'method': 'IN_APP',
        'language': state.lang == AppLang.km ? 'km' : 'en',
      });
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('${state.tr('Sign Agreement')}: ${ag['doc_no'] ?? ''}')),
        );
      }
      await _load();
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString())));
    }
  }

  Future<void> _openPayInvoiceSheet(Map<String, dynamic> inv) async {
    final state = AppScope.of(context);
    final refCtrl = TextEditingController(text: 'MOB-${DateTime.now().millisecondsSinceEpoch % 100000}');
    String method = 'TRANSFER';
    String? evidenceRef;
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
              Text('${state.tr('Record Payment')} (${inv['doc_no'] ?? ''})', style: Theme.of(ctx).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
              const SizedBox(height: 6),
              Text('Due: ${inv['due']} ${inv['currency'] ?? 'USD'} · Paid: ${inv['paid'] ?? 0}', style: Theme.of(ctx).textTheme.bodySmall),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                initialValue: method,
                items: const [
                  DropdownMenuItem(value: 'TRANSFER', child: Text('KHQR / Bank Transfer')),
                  DropdownMenuItem(value: 'CASH', child: Text('Cash')),
                ],
                onChanged: (v) => setModal(() => method = v ?? 'TRANSFER'),
              ),
              const SizedBox(height: 10),
              TextField(controller: refCtrl, decoration: InputDecoration(labelText: state.tr('Transfer Ref'))),
              const SizedBox(height: 10),
              OutlinedButton.icon(
                onPressed: busy
                    ? null
                    : () async {
                        try {
                          final picked = await ImagePicker().pickImage(source: ImageSource.gallery, imageQuality: 80);
                          if (picked == null) return;
                          setModal(() => busy = true);
                          final bytes = await picked.readAsBytes();
                          final ref = await state.api.uploadEvidence(bytes, picked.name, purpose: 'PAYMENT');
                          setModal(() {
                            evidenceRef = ref;
                            busy = false;
                          });
                        } catch (e) {
                          setModal(() {
                            busy = false;
                            err = e.toString();
                          });
                        }
                      },
                icon: const Icon(Icons.camera_alt_outlined),
                label: Text(evidenceRef != null ? 'Uploaded: $evidenceRef' : state.tr('Capture Photo')),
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
                            final intent = await state.api.post('/intents/generate', {
                              'order_id': inv['order_id'],
                              'purpose': 'BALANCE',
                              'provider': method == 'CASH' ? 'CASH' : 'KHQR',
                            }) as Map<String, dynamic>;
                            await state.api.post('/payments/record', {
                              'intent_id': intent['id'],
                              'method': method,
                              'amount': intent['amount'],
                              'transfer_ref': refCtrl.text.trim(),
                              if (evidenceRef != null && evidenceRef!.isNotEmpty) 'evidence_ref': evidenceRef,
                            });
                            if (ctx.mounted) {
                              Navigator.of(ctx).pop();
                              ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(state.tr('Record Payment'))));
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

  Future<void> _openRecordProofSheet(Map<String, dynamic> shipment) async {
    final state = AppScope.of(context);
    final recipientCtrl = TextEditingController();
    final refCtrl = TextEditingController(text: 'PHOTO-${shipment['doc_no'] ?? 'PROOF'}');
    final reasonCtrl = TextEditingController();
    String result = 'DELIVERED';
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
              Text('${state.tr('Record Proof')} (${shipment['doc_no'] ?? ''})', style: Theme.of(ctx).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                initialValue: result,
                items: const [
                  DropdownMenuItem(value: 'DELIVERED', child: Text('DELIVERED')),
                  DropdownMenuItem(value: 'FAILED', child: Text('FAILED')),
                  DropdownMenuItem(value: 'RETURNED', child: Text('RETURNED')),
                ],
                onChanged: (v) => setModal(() => result = v ?? 'DELIVERED'),
              ),
              const SizedBox(height: 10),
              TextField(controller: recipientCtrl, decoration: InputDecoration(labelText: state.tr('Recipient'))),
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(child: TextField(controller: refCtrl, decoration: InputDecoration(labelText: state.tr('Proof Reference')))),
                  const SizedBox(width: 8),
                  IconButton.filledTonal(
                    tooltip: state.tr('Capture Photo'),
                    onPressed: busy
                        ? null
                        : () async {
                            try {
                              final picked = await ImagePicker().pickImage(source: ImageSource.gallery, imageQuality: 80);
                              if (picked == null) return;
                              setModal(() => busy = true);
                              final bytes = await picked.readAsBytes();
                              final ref = await state.api.uploadEvidence(bytes, picked.name, purpose: 'DELIVERY_PROOF');
                              setModal(() {
                                refCtrl.text = ref;
                                busy = false;
                              });
                            } catch (e) {
                              setModal(() {
                                busy = false;
                                err = e.toString();
                              });
                            }
                          },
                    icon: const Icon(Icons.camera_alt_outlined),
                  ),
                ],
              ),
              if (result != 'DELIVERED') ...[
                const SizedBox(height: 10),
                TextField(controller: reasonCtrl, decoration: const InputDecoration(labelText: 'Reason')),
              ],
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
                            await state.api.post('/proofs/record', {
                              'shipment_id': shipment['id'],
                              'result': result,
                              'recipient_ref': recipientCtrl.text.trim(),
                              'proof_ref': refCtrl.text.trim(),
                              if (result != 'DELIVERED') 'reason': reasonCtrl.text.trim(),
                            });
                            if (ctx.mounted) Navigator.of(ctx).pop();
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

  Future<void> _openVerifyProofSheet(Map<String, dynamic> proof) async {
    final state = AppScope.of(context);
    final codeCtrl = TextEditingController();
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
              Text(state.tr('Verify Delivery'), style: Theme.of(ctx).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
              const SizedBox(height: 10),
              TextField(controller: codeCtrl, decoration: InputDecoration(labelText: state.tr('Release Code'))),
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
                            await state.api.post('/proofs/${proof['id']}/verify', {
                              if (codeCtrl.text.trim().isNotEmpty) 'release_code': codeCtrl.text.trim(),
                            });
                            if (ctx.mounted) Navigator.of(ctx).pop();
                            await _load();
                          } catch (e) {
                            setModal(() {
                              busy = false;
                              err = e.toString();
                            });
                          }
                        },
                  child: Text(busy ? '...' : state.tr('Verify Delivery')),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _traceLot() async {
    final code = _lotCtrl.text.trim();
    if (code.isEmpty) return;
    final state = AppScope.of(context);
    setState(() {
      _trace = null;
      _traceError = null;
    });
    try {
      final found = await state.api.get('/lots?q=${Uri.encodeComponent(code)}&page_size=1');
      if (found is List && found.isNotEmpty) {
        final lotId = (found.first as Map<String, dynamic>)['id'].toString();
        final traced = await state.api.post('/lot-links/$lotId/trace', {}) as Map<String, dynamic>;
        setState(() => _trace = traced);
      } else {
        setState(() => _traceError = 'Lot not found: $code');
      }
    } catch (e) {
      setState(() => _traceError = e.toString());
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    if (state.user == null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: KfEmptyState(
            icon: Icons.lock_outline_rounded,
            title: state.tr('Sign In'),
            subtitle: state.tr('Sign in to manage reservations, orders, and shipments.'),
            actionLabel: state.tr('Sign In'),
            onAction: () async {
              await Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const LoginScreen()));
              _load();
            },
          ),
        ),
      );
    }

    return Column(
      children: [
        TabBar(
          controller: _tabs,
          isScrollable: true,
          tabs: [
            Tab(text: state.tr('Reservations')),
            Tab(text: state.tr('Orders')),
            Tab(text: state.tr('Offers')),
            Tab(text: state.tr('Agreements')),
            Tab(text: state.tr('Invoices')),
            Tab(text: state.tr('Shipments')),
            Tab(text: state.tr('Farmer')),
            Tab(text: state.tr('Inspections')),
            Tab(text: state.tr('Trace Lot')),
          ],
        ),
        Expanded(
          child: _loading
              ? const Center(child: CircularProgressIndicator())
              : TabBarView(
                  controller: _tabs,
                  children: [
                    _reservationsTab(state),
                    _docList(_orders, state, subtitle: (r) => (r['created_at'] ?? '').toString().split('T').first),
                    _offersTab(state),
                    _agreementsTab(state),
                    _invoicesTab(state),
                    _shipmentsTab(state),
                    const FarmerOpsView(),
                    const InspectorScreen(),
                    _buildTraceTab(state),
                  ],
                ),
        ),
      ],
    );
  }

  Widget _reservationsTab(AppState state) {
    if (_reservations.isEmpty) {
      return RefreshIndicator(
        onRefresh: _load,
        child: ListView(children: [Padding(padding: const EdgeInsets.all(32), child: Center(child: Text(state.tr('No records found'))))]),
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView.builder(
        padding: const EdgeInsets.all(14),
        itemCount: _reservations.length,
        itemBuilder: (_, i) {
          final r = _reservations[i];
          final canOrder = r['status'] == 'HELD';
          return Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: ListTile(
              title: Text((r['doc_no'] ?? r['id']).toString(), style: const TextStyle(fontWeight: FontWeight.bold)),
              subtitle: Text('${r['quantity'] ?? ''} kg · ${r['unit_price'] ?? r['rate'] ?? ''} ${r['currency'] ?? 'USD'}'),
              trailing: canOrder
                  ? FilledButton(onPressed: () => _convertHoldToOrder(r['id'].toString()), child: Text(state.tr('Create Order')))
                  : KfStatusPill(label: (r['status'] ?? '').toString()),
            ),
          );
        },
      ),
    );
  }

  Widget _offersTab(AppState state) {
    if (_offers.isEmpty) {
      return RefreshIndicator(
        onRefresh: _load,
        child: ListView(children: [Padding(padding: const EdgeInsets.all(32), child: Center(child: Text(state.tr('No records found'))))]),
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView.builder(
        padding: const EdgeInsets.all(14),
        itemCount: _offers.length,
        itemBuilder: (_, i) {
          final o = _offers[i];
          final myTurn = o['my_turn'] == true;
          return Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: ListTile(
              title: Text((o['doc_no'] ?? o['id']).toString(), style: const TextStyle(fontWeight: FontWeight.bold)),
              subtitle: Text('${o['quantity'] ?? ''} kg · ${o['price'] ?? ''} ${o['currency'] ?? 'USD'} · ${o['status'] ?? ''}'),
              trailing: myTurn
                  ? FilledButton(onPressed: () => _acceptOffer(o), child: Text(state.tr('Accept')))
                  : KfStatusPill(label: (o['status'] ?? '').toString()),
            ),
          );
        },
      ),
    );
  }

  Widget _agreementsTab(AppState state) {
    if (_agreements.isEmpty) {
      return RefreshIndicator(
        onRefresh: _load,
        child: ListView(children: [Padding(padding: const EdgeInsets.all(32), child: Center(child: Text(state.tr('No records found'))))]),
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView.builder(
        padding: const EdgeInsets.all(14),
        itemCount: _agreements.length,
        itemBuilder: (_, i) {
          final ag = _agreements[i];
          final canSign = ag['status'] == 'SUBMITTED';
          return Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: ListTile(
              title: Text((ag['doc_no'] ?? ag['id']).toString(), style: const TextStyle(fontWeight: FontWeight.bold)),
              subtitle: Text('Rev ${ag['revision'] ?? 1} · ${ag['status'] ?? ''}'),
              trailing: canSign
                  ? FilledButton(onPressed: () => _signAgreement(ag), child: Text(state.tr('Sign Agreement')))
                  : KfStatusPill(label: (ag['status'] ?? '').toString()),
            ),
          );
        },
      ),
    );
  }

  Widget _invoicesTab(AppState state) {
    if (_invoices.isEmpty) {
      return RefreshIndicator(
        onRefresh: _load,
        child: ListView(children: [Padding(padding: const EdgeInsets.all(32), child: Center(child: Text(state.tr('No records found'))))]),
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView.builder(
        padding: const EdgeInsets.all(14),
        itemCount: _invoices.length,
        itemBuilder: (_, i) {
          final inv = _invoices[i];
          final due = (inv['due'] as num?)?.toDouble() ?? 0;
          final paid = (inv['paid'] as num?)?.toDouble() ?? 0;
          final open = inv['status'] == 'ISSUED' && due > paid;
          return Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: ListTile(
              title: Text((inv['doc_no'] ?? inv['id']).toString(), style: const TextStyle(fontWeight: FontWeight.bold)),
              subtitle: Text('Due: ${state.fmtUsd(due)} · Paid: ${state.fmtUsd(paid)}'),
              trailing: open
                  ? FilledButton(onPressed: () => _openPayInvoiceSheet(inv), child: Text(state.tr('Pay Now')))
                  : KfStatusPill(label: (inv['status'] ?? '').toString()),
            ),
          );
        },
      ),
    );
  }

  Widget _shipmentsTab(AppState state) {
    if (_shipments.isEmpty) {
      return RefreshIndicator(
        onRefresh: _load,
        child: ListView(children: [Padding(padding: const EdgeInsets.all(32), child: Center(child: Text(state.tr('No records found'))))]),
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView.builder(
        padding: const EdgeInsets.all(14),
        itemCount: _shipments.length,
        itemBuilder: (_, i) {
          final s = _shipments[i];
          final sid = (s['id'] ?? '').toString();
          final releaseCode = s['release_code']?.toString();
          final pendingProof = _proofs.cast<Map<String, dynamic>?>().firstWhere(
                (p) => p?['shipment_id']?.toString() == sid && p?['can_verify'] == true,
                orElse: () => null,
              );
          return Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: ListTile(
              title: Text((s['doc_no'] ?? sid).toString(), style: const TextStyle(fontWeight: FontWeight.bold)),
              subtitle: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('${s['mode'] ?? ''} · ${s['status'] ?? ''}'),
                  if (releaseCode != null && releaseCode.isNotEmpty)
                    Text('${state.tr('Release Code')}: $releaseCode', style: TextStyle(fontWeight: FontWeight.bold, color: Theme.of(context).colorScheme.primary)),
                ],
              ),
              trailing: pendingProof != null
                  ? FilledButton(
                      onPressed: () => _openVerifyProofSheet(pendingProof),
                      child: Text(state.tr('Verify Delivery')),
                    )
                  : s['status'] == 'DISPATCHED'
                      ? FilledButton.tonal(
                          onPressed: () => _openRecordProofSheet(s),
                          child: Text(state.tr('Record Proof')),
                        )
                      : Chip(label: Text((s['status'] ?? '').toString(), style: const TextStyle(fontSize: 11))),
            ),
          );
        },
      ),
    );
  }

  Widget _docList(
    List<Map<String, dynamic>> rows,
    AppState state, {
    required String Function(Map<String, dynamic>) subtitle,
  }) {
    if (rows.isEmpty) {
      return RefreshIndicator(
        onRefresh: _load,
        child: ListView(children: [Padding(padding: const EdgeInsets.all(32), child: Center(child: Text(state.tr('No records found'))))]),
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView.builder(
        padding: const EdgeInsets.all(14),
        itemCount: rows.length,
        itemBuilder: (_, i) {
          final r = rows[i];
          return Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: ListTile(
              title: Text((r['doc_no'] ?? r['id'] ?? '').toString(), style: const TextStyle(fontWeight: FontWeight.w700)),
              subtitle: Text(subtitle(r)),
              trailing: KfStatusPill(label: (r['status'] ?? '').toString()),
            ),
          );
        },
      ),
    );
  }

  Widget _buildTraceTab(AppState state) {
    final farm = _trace?['farm'] as Map<String, dynamic>?;
    final crop = _trace?['crop'] as Map<String, dynamic>?;
    final season = _trace?['season'] as Map<String, dynamic>?;
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Row(
          children: [
            Expanded(
              child: TextField(
                controller: _lotCtrl,
                onSubmitted: (_) => _traceLot(),
                decoration: const InputDecoration(hintText: 'LOT-2026-0001'),
              ),
            ),
            const SizedBox(width: 6),
            IconButton.filledTonal(
              tooltip: state.tr('Scan QR'),
              onPressed: () async {
                final scanned = await Navigator.of(context).push<String>(
                  MaterialPageRoute<String>(builder: (_) => const QrScannerScreen()),
                );
                if (scanned != null && scanned.isNotEmpty) {
                  _lotCtrl.text = scanned;
                  await _traceLot();
                }
              },
              icon: const Icon(Icons.qr_code_scanner),
            ),
            const SizedBox(width: 6),
            FilledButton(onPressed: _traceLot, child: Text(state.tr('Trace Lot'))),
          ],
        ),
        if (_traceError != null) ...[
          const SizedBox(height: 12),
          Text(_traceError!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
        ],
        if (_trace != null) ...[
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Farm: ${farm?['display_name'] ?? '—'} (${farm?['province'] ?? ''})', style: const TextStyle(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 6),
                  Text('Crop: ${crop?['name_en'] ?? '—'} · ${crop?['variety'] ?? ''}'),
                  Text('Season: ${season?['doc_no'] ?? '—'}'),
                  Text('Grade: ${_trace?['grade'] ?? '—'} · Harvested: ${_trace?['harvest_on'] ?? '—'}'),
                ],
              ),
            ),
          ),
        ],
      ],
    );
  }
}
