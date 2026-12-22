import 'package:flutter/material.dart';

import '../core/app_state.dart';

class NotificationsScreen extends StatefulWidget {
  const NotificationsScreen({super.key});

  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends State<NotificationsScreen> {
  List<Map<String, dynamic>> _items = [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _load());
  }

  Future<void> _load() async {
    final state = AppScope.of(context);
    if (state.user == null) {
      setState(() => _loading = false);
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final res = await state.api.get('/notifications?limit=100') as Map<String, dynamic>;
      final list = (res['items'] as List?) ?? [];
      if (!mounted) return;
      setState(() {
        _items = list.cast<Map<String, dynamic>>();
      });
      await state.refreshUnreadCount();
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _markAllRead() async {
    final state = AppScope.of(context);
    try {
      await state.api.post('/notifications/read-all');
      await _load();
    } catch (_) {}
  }

  Future<void> _markRead(String id) async {
    final state = AppScope.of(context);
    try {
      await state.api.post('/notifications/$id/read');
      await _load();
    } catch (_) {}
  }

  Future<void> _acknowledge(String id, int? rev) async {
    final state = AppScope.of(context);
    try {
      await state.api.post('/notifications/$id/acknowledge', rev != null ? {'revision': rev} : {});
      await _load();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString())));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final scheme = Theme.of(context).colorScheme;

    return Scaffold(
      appBar: AppBar(
        title: Text(state.tr('Notifications')),
        actions: [
          if (_items.any((n) => n['is_read'] != true))
            TextButton(
              onPressed: _markAllRead,
              child: Text(state.tr('Mark all read')),
            ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Padding(padding: const EdgeInsets.all(20), child: Text(_error!)))
              : RefreshIndicator(
                  onRefresh: _load,
                  child: _items.isEmpty
                      ? ListView(
                          children: [
                            Padding(
                              padding: const EdgeInsets.all(32),
                              child: Center(child: Text(state.tr('No records found'))),
                            ),
                          ],
                        )
                      : ListView.builder(
                          padding: const EdgeInsets.all(14),
                          itemCount: _items.length,
                          itemBuilder: (_, i) {
                            final n = _items[i];
                            final id = (n['id'] ?? '').toString();
                            final unread = n['is_read'] != true;
                            final acked = n['ack_at'] != null;
                            final rev = (n['revision'] as num?)?.toInt();
                            return Card(
                              margin: const EdgeInsets.only(bottom: 10),
                              color: unread ? scheme.primary.withValues(alpha: 0.06) : null,
                              child: ListTile(
                                leading: Icon(
                                  unread ? Icons.notifications_active : Icons.notifications_none,
                                  color: unread ? scheme.primary : null,
                                ),
                                title: Text(
                                  (n['title'] ?? '').toString(),
                                  style: TextStyle(fontWeight: unread ? FontWeight.bold : FontWeight.w500),
                                ),
                                subtitle: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    if ((n['message'] ?? '').toString().isNotEmpty)
                                      Text((n['message'] ?? '').toString()),
                                    const SizedBox(height: 4),
                                    Text(
                                      '${(n['state'] ?? 'DELIVERED')} · ${(n['created_at'] ?? '').toString().split('T').first}',
                                      style: Theme.of(context).textTheme.bodySmall,
                                    ),
                                  ],
                                ),
                                trailing: !acked && n['event_type'] != null
                                    ? TextButton(
                                        onPressed: () => _acknowledge(id, rev),
                                        child: Text(state.tr('Acknowledge')),
                                      )
                                    : unread
                                        ? IconButton(
                                            icon: const Icon(Icons.done),
                                            onPressed: () => _markRead(id),
                                          )
                                        : null,
                              ),
                            );
                          },
                        ),
                ),
    );
  }
}
