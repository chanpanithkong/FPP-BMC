import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../core/app_state.dart';

class InspectorScreen extends StatefulWidget {
  const InspectorScreen({super.key});

  @override
  State<InspectorScreen> createState() => _InspectorScreenState();
}

class _InspectorScreenState extends State<InspectorScreen> {
  List<Map<String, dynamic>> _inspections = [];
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
      final res = await state.api.get('/inspections?page_size=25').catchError((_) => []);
      if (!mounted) return;
      setState(() {
        _inspections = (res is List ? res : []).cast<Map<String, dynamic>>();
      });
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _openFindingSheet(Map<String, dynamic> ins) async {
    final state = AppScope.of(context);
    final missing = ((ins['missing'] as List?) ?? []).map((e) => e.toString()).toList();
    final criteria = ((ins['criteria'] as List?) ?? []).map((e) => (e as Map<String, dynamic>)['name'].toString()).toList();
    final options = missing.isNotEmpty ? missing : (criteria.isNotEmpty ? criteria : ['Grade']);
    String criterion = options.first;
    String outcome = 'PASS';
    final obsCtrl = TextEditingController(text: 'Meets contract standard');
    String? photoRef;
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
              Text('${state.tr('Record Finding')} (${ins['doc_no'] ?? ''})', style: Theme.of(ctx).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                initialValue: criterion,
                items: options.map((c) => DropdownMenuItem(value: c, child: Text(c))).toList(),
                onChanged: (v) => setModal(() => criterion = v ?? options.first),
              ),
              const SizedBox(height: 10),
              DropdownButtonFormField<String>(
                initialValue: outcome,
                items: const [
                  DropdownMenuItem(value: 'PASS', child: Text('PASS')),
                  DropdownMenuItem(value: 'FAIL', child: Text('FAIL')),
                ],
                onChanged: (v) => setModal(() => outcome = v ?? 'PASS'),
              ),
              const SizedBox(height: 10),
              TextField(controller: obsCtrl, decoration: const InputDecoration(labelText: 'Observed')),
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
                          final ref = await state.api.uploadEvidence(bytes, picked.name, purpose: 'INSPECTION');
                          setModal(() {
                            photoRef = ref;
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
                label: Text(photoRef != null ? 'Uploaded: $photoRef' : state.tr('Capture Photo')),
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
                            await state.api.post('/findings/record', {
                              'inspection_id': ins['id'],
                              'criterion': criterion,
                              'observed': obsCtrl.text.trim(),
                              'outcome': outcome,
                              if (photoRef != null && photoRef!.isNotEmpty) 'photo_ref': photoRef,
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

  Future<void> _submitInspection(String id) async {
    final state = AppScope.of(context);
    try {
      await state.api.post('/inspections/$id/submit', {});
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(state.tr('Submit Inspection'))));
      }
      await _load();
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString())));
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    if (_loading) return const Center(child: CircularProgressIndicator());
    if (_inspections.isEmpty) {
      return RefreshIndicator(
        onRefresh: _load,
        child: ListView(children: [Padding(padding: const EdgeInsets.all(32), child: Center(child: Text(state.tr('No records found'))))]),
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView.builder(
        padding: const EdgeInsets.all(14),
        itemCount: _inspections.length,
        itemBuilder: (_, i) {
          final ins = _inspections[i];
          final missing = (ins['missing'] as List?) ?? [];
          final isOpen = ins['status'] == 'OPEN';
          return Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: ListTile(
              title: Text((ins['doc_no'] ?? ins['id']).toString(), style: const TextStyle(fontWeight: FontWeight.bold)),
              subtitle: Text('${ins['presented'] ?? 0} kg · ${ins['status'] ?? ''}${missing.isNotEmpty ? ' · Missing: ${missing.length}' : ''}'),
              trailing: isOpen
                  ? (missing.isNotEmpty
                      ? FilledButton.tonal(
                          onPressed: () => _openFindingSheet(ins),
                          child: Text(state.tr('Record Finding')),
                        )
                      : FilledButton(
                          onPressed: () => _submitInspection(ins['id'].toString()),
                          child: Text(state.tr('Submit Inspection')),
                        ))
                  : Chip(label: Text((ins['status'] ?? '').toString(), style: const TextStyle(fontSize: 11))),
            ),
          );
        },
      ),
    );
  }
}
