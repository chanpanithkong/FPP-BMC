import 'package:flutter/material.dart';

import '../core/app_state.dart';
import '../core/i18n.dart';
import '../models/models.dart';
import '../widgets/kf_widgets.dart';
import 'home_screen.dart';

class SearchScreen extends StatefulWidget {
  final String? initialProvince;

  const SearchScreen({super.key, this.initialProvince});

  @override
  State<SearchScreen> createState() => _SearchScreenState();
}

class _SearchScreenState extends State<SearchScreen> {
  final _qCtrl = TextEditingController();
  String _cropId = '';
  String _province = '';
  String _stage = '';

  @override
  void initState() {
    super.initState();
    _province = widget.initialProvince ?? '';
  }

  @override
  void didUpdateWidget(covariant SearchScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.initialProvince != oldWidget.initialProvince && widget.initialProvince != null) {
      _province = widget.initialProvince!;
      _apply();
    }
  }

  void _apply() {
    AppScope.of(context).loadStorefront(
      q: _qCtrl.text,
      cropId: _cropId,
      province: _province,
      stage: _stage,
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final sf = state.storefront;

    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 28),
      children: [
        TextField(
          controller: _qCtrl,
          onSubmitted: (_) => _apply(),
          decoration: InputDecoration(
            hintText: state.tr('Search crop, variety, province...'),
            prefixIcon: const Icon(Icons.search_rounded),
            suffixIcon: _qCtrl.text.isNotEmpty
                ? IconButton(
                    icon: const Icon(Icons.close_rounded),
                    onPressed: () {
                      _qCtrl.clear();
                      _apply();
                    },
                  )
                : IconButton(icon: const Icon(Icons.tune_rounded), onPressed: _apply),
          ),
        ),
        const SizedBox(height: 10),
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: Row(
            children: [
              for (final st in ['', 'AVAILABLE', 'READY', 'GROWING'])
                Padding(
                  padding: const EdgeInsets.only(right: 8),
                  child: ChoiceChip(
                    label: Text(st.isEmpty ? state.tr('All Stages') : state.tr(st)),
                    selected: _stage == st,
                    onSelected: (_) {
                      setState(() => _stage = st);
                      _apply();
                    },
                  ),
                ),
            ],
          ),
        ),
        const SizedBox(height: 10),
        DropdownButtonFormField<String>(
          initialValue: _cropId,
          isExpanded: true,
          decoration: InputDecoration(
            prefixIcon: const Icon(Icons.eco_outlined, size: 18),
            labelText: state.tr('All Crops'),
          ),
          items: [
            DropdownMenuItem(value: '', child: Text(state.tr('All Crops'))),
            ...(sf?.crops ?? []).map(
              (c) => DropdownMenuItem(
                value: c.id,
                child: Text(state.lang == AppLang.km && c.nameKm.isNotEmpty ? c.nameKm : c.nameEn, overflow: TextOverflow.ellipsis),
              ),
            ),
          ],
          onChanged: (v) {
            setState(() => _cropId = v ?? '');
            _apply();
          },
        ),
        const SizedBox(height: 16),
        if (state.loadingStorefront)
          const Center(child: Padding(padding: EdgeInsets.all(24), child: CircularProgressIndicator()))
        else if ((sf?.listings ?? []).isEmpty)
          KfEmptyState(
            icon: Icons.search_off_rounded,
            title: state.tr('No records found'),
            actionLabel: state.tr('All Stages'),
            onAction: () {
              _qCtrl.clear();
              setState(() {
                _cropId = '';
                _province = '';
                _stage = '';
              });
              _apply();
            },
          )
        else
          ...sf!.listings.map((item) => ListingCard(item: item)),
      ],
    );
  }
}

Future<void> showReserveSheet(BuildContext context, ListingItem item) async {
  final state = AppScope.of(context);
  if (state.user == null) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(state.tr('Sign in to manage reservations, orders, and shipments.'))),
    );
    return;
  }

  final qtyCtrl = TextEditingController(text: item.minimum.toStringAsFixed(0));
  bool busy = false;
  String? error;

  await showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    builder: (ctx) => StatefulBuilder(
      builder: (ctx, setModalState) => Padding(
        padding: EdgeInsets.fromLTRB(20, 20, 20, MediaQuery.of(ctx).viewInsets.bottom + 24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(state.tr('Reserve Produce'), style: Theme.of(ctx).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
            const SizedBox(height: 6),
            Text('${item.headline} (${item.docNo})', style: Theme.of(ctx).textTheme.bodySmall),
            Text('${state.tr('Minimum')}: ${item.minimum.round()} ${item.unit} · ${state.tr('Available')}: ${item.available.round()} ${item.unit}', style: Theme.of(ctx).textTheme.bodySmall),
            const SizedBox(height: 14),
            TextField(
              controller: qtyCtrl,
              keyboardType: const TextInputType.numberWithOptions(decimal: true),
              decoration: InputDecoration(labelText: state.tr('Quantity (kg)')),
            ),
            if (error != null) ...[
              const SizedBox(height: 8),
              Text(error!, style: TextStyle(color: Theme.of(ctx).colorScheme.error, fontSize: 12)),
            ],
            const SizedBox(height: 14),
            SizedBox(
              width: double.infinity,
              child: FilledButton(
                onPressed: busy
                    ? null
                    : () async {
                        final qty = double.tryParse(qtyCtrl.text.trim());
                        if (qty == null || qty <= 0) {
                          setModalState(() => error = 'Enter a valid quantity');
                          return;
                        }
                        setModalState(() {
                          busy = true;
                          error = null;
                        });
                        try {
                          await state.api.post('/reservations', {
                            'listing_id': item.id,
                            'quantity': qty,
                          });
                          if (ctx.mounted) {
                            Navigator.of(ctx).pop();
                            ScaffoldMessenger.of(context).showSnackBar(
                              SnackBar(content: Text('${state.tr('Confirm Hold')}: ${qty.round()} ${item.unit}')),
                            );
                          }
                          await state.loadStorefront();
                        } catch (e) {
                          setModalState(() {
                            busy = false;
                            error = e.toString();
                          });
                        }
                      },
                child: Text(busy ? '...' : state.tr('Confirm Hold')),
              ),
            ),
          ],
        ),
      ),
    ),
  );
}

Future<void> showOfferSheet(BuildContext context, ListingItem item) async {
  final state = AppScope.of(context);
  if (state.user == null) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(state.tr('Sign in to manage reservations, orders, and shipments.'))),
    );
    return;
  }

  final qtyCtrl = TextEditingController(text: item.minimum.toStringAsFixed(0));
  final priceCtrl = TextEditingController(text: item.rate.toStringAsFixed(2));
  bool busy = false;
  String? error;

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
            Text(state.tr('Make Offer'), style: Theme.of(ctx).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
            const SizedBox(height: 6),
            Text('${item.headline} (${item.docNo})', style: Theme.of(ctx).textTheme.bodySmall),
            const SizedBox(height: 12),
            TextField(
              controller: qtyCtrl,
              keyboardType: const TextInputType.numberWithOptions(decimal: true),
              decoration: InputDecoration(labelText: state.tr('Quantity (kg)')),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: priceCtrl,
              keyboardType: const TextInputType.numberWithOptions(decimal: true),
              decoration: InputDecoration(labelText: state.tr('Price per kg (USD)')),
            ),
            if (error != null) ...[
              const SizedBox(height: 8),
              Text(error!, style: TextStyle(color: Theme.of(ctx).colorScheme.error, fontSize: 12)),
            ],
            const SizedBox(height: 14),
            SizedBox(
              width: double.infinity,
              child: FilledButton(
                onPressed: busy
                    ? null
                    : () async {
                        final qty = double.tryParse(qtyCtrl.text.trim());
                        final price = double.tryParse(priceCtrl.text.trim());
                        if (qty == null || qty <= 0 || price == null || price <= 0) {
                          setModal(() => error = 'Enter valid quantity and price');
                          return;
                        }
                        setModal(() {
                          busy = true;
                          error = null;
                        });
                        try {
                          final exp = DateTime.now().toUtc().add(const Duration(days: 3)).toIso8601String();
                          final created = await state.api.post('/offers', {
                            'listing_id': item.id,
                            'quantity': qty,
                            'price': price,
                            'currency': item.currency,
                            'expires_at': exp,
                          }) as Map<String, dynamic>;
                          final oid = created['id']?.toString();
                          if (oid != null && oid.isNotEmpty) {
                            await state.api.post('/offers/$oid/submit', {});
                          }
                          if (ctx.mounted) {
                            Navigator.of(ctx).pop();
                            ScaffoldMessenger.of(context).showSnackBar(
                              SnackBar(content: Text('${state.tr('Make Offer')}: ${created['doc_no'] ?? ''}')),
                            );
                          }
                        } catch (e) {
                          setModal(() {
                            busy = false;
                            error = e.toString();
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
