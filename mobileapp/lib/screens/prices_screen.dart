import 'package:flutter/material.dart';

import '../core/app_state.dart';
import '../core/i18n.dart';
import '../core/theme.dart';
import '../models/models.dart';
import '../widgets/kf_widgets.dart';

class PricesScreen extends StatelessWidget {
  const PricesScreen({super.key});

  Future<void> _openBidSheet(BuildContext context, AuctionItem auction) async {
    final state = AppScope.of(context);
    if (state.user == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(state.tr('Sign in to manage reservations, orders, and shipments.'))),
      );
      return;
    }
    final amountCtrl = TextEditingController(text: (auction.minimumRate + 0.02).toStringAsFixed(2));
    final qtyCtrl = TextEditingController(text: '1000');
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
              Text('${state.tr('Place Bid')} (${auction.docNo})', style: Theme.of(ctx).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
              const SizedBox(height: 6),
              Text('${auction.headline} · ${state.tr('Opening')}: ${state.fmtUsd(auction.minimumRate)}', style: Theme.of(ctx).textTheme.bodySmall),
              const SizedBox(height: 12),
              TextField(
                controller: amountCtrl,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: InputDecoration(labelText: state.tr('Price per kg (USD)')),
              ),
              const SizedBox(height: 10),
              TextField(
                controller: qtyCtrl,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: InputDecoration(labelText: state.tr('Quantity (kg)')),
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
                          final amt = double.tryParse(amountCtrl.text.trim());
                          final qty = double.tryParse(qtyCtrl.text.trim());
                          if (amt == null || amt <= 0 || qty == null || qty <= 0) {
                            setModal(() => err = 'Enter valid price and quantity');
                            return;
                          }
                          setModal(() {
                            busy = true;
                            err = null;
                          });
                          try {
                            final created = await state.api.post('/bids', {
                              'auction_id': auction.id,
                              'amount': amt,
                              'quantity': qty,
                            }) as Map<String, dynamic>;
                            final bidId = created['id']?.toString();
                            if (bidId != null && bidId.isNotEmpty) {
                              await state.api.post('/bids/$bidId/submit', {});
                            }
                            if (ctx.mounted) {
                              Navigator.of(ctx).pop();
                              ScaffoldMessenger.of(context).showSnackBar(
                                SnackBar(content: Text('${state.tr('Place Bid')}: ${state.fmtUsd(amt)}/kg')),
                              );
                            }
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

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final sf = state.storefront;

    return RefreshIndicator(
      onRefresh: () => state.loadStorefront(),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 14, 16, 28),
        children: [
          KfSectionHeader(title: state.tr('Verified Price Bulletins')),
          const SizedBox(height: 10),
          if ((sf?.priceBulletins ?? []).isEmpty)
            KfEmptyState(icon: Icons.trending_up_rounded, title: state.tr('No records found'))
          else
            ...sf!.priceBulletins.map((b) {
              final crop = state.lang == AppLang.km && b.cropNameKm.isNotEmpty ? b.cropNameKm : b.cropNameEn;
              return Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: Card(
                  child: ListTile(
                    contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                    leading: KfCropAvatar(cropName: b.cropNameEn, size: 42),
                    title: Text('$crop (${b.grade})', style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14.5)),
                    subtitle: Text('${b.area} · ${b.sampleCount} samples · ${b.periodOn}', style: Theme.of(context).textTheme.bodySmall),
                    trailing: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      crossAxisAlignment: CrossAxisAlignment.end,
                      children: [
                        Text(
                          b.median != null ? '${state.fmtUsd(b.median!)}/${b.unit}' : '—',
                          style: TextStyle(
                            fontWeight: FontWeight.w800,
                            fontSize: 15,
                            color: Theme.of(context).colorScheme.primary,
                            fontFeatures: const [FontFeature.tabularFigures()],
                          ),
                        ),
                        if (b.median != null)
                          Text(state.fmtKhr(b.median!), style: Theme.of(context).textTheme.bodySmall?.copyWith(fontSize: 11)),
                      ],
                    ),
                  ),
                ),
              );
            }),
          const SizedBox(height: 20),
          KfSectionHeader(title: state.tr('Open Harvest Auctions')),
          const SizedBox(height: 10),
          if ((sf?.auctions ?? []).isEmpty)
            KfEmptyState(icon: Icons.gavel_rounded, title: state.tr('No records found'))
          else
            ...sf!.auctions.map(
              (a) => Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: Card(
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Row(
                      children: [
                        Container(
                          width: 44,
                          height: 44,
                          decoration: BoxDecoration(
                            color: KfColors.harvestGold.withValues(alpha: 0.15),
                            borderRadius: BorderRadius.circular(14),
                          ),
                          child: const Icon(Icons.gavel_rounded, color: KfColors.harvestGold),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(a.headline, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14.5)),
                              const SizedBox(height: 3),
                              Text(
                                '${a.docNo} · ${a.province} · ${state.tr('Opening')}: ${state.fmtUsd(a.minimumRate)}',
                                style: Theme.of(context).textTheme.bodySmall,
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(width: 8),
                        FilledButton.tonal(
                          onPressed: () => _openBidSheet(context, a),
                          child: Text(state.tr('Place Bid')),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}
