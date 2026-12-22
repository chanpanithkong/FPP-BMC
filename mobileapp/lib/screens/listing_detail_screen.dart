import 'package:flutter/material.dart';

import '../core/app_state.dart';
import '../core/i18n.dart';
import '../models/models.dart';
import '../widgets/kf_widgets.dart';
import 'search_screen.dart';

class ListingDetailScreen extends StatelessWidget {
  final ListingItem item;

  const ListingDetailScreen({super.key, required this.item});

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final scheme = Theme.of(context).colorScheme;
    final crop = state.lang == AppLang.km && item.cropNameKm.isNotEmpty ? item.cropNameKm : item.cropNameEn;

    return Scaffold(
      appBar: AppBar(title: Text(state.tr('Listing Details'))),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 14, 16, 28),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(18),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      KfCropAvatar(cropName: item.cropNameEn, size: 54),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                KfStatusPill(label: state.tr(item.stage), statusKey: item.stage),
                                const Spacer(),
                                Text(item.docNo, style: Theme.of(context).textTheme.bodySmall),
                              ],
                            ),
                            const SizedBox(height: 6),
                            Text(crop, style: Theme.of(context).textTheme.titleMedium),
                            Text('${item.variety} · ${state.tr('Grade')} ${item.grade}', style: Theme.of(context).textTheme.bodySmall),
                          ],
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 14),
                  Text(item.headline, style: Theme.of(context).textTheme.titleLarge),
                  const SizedBox(height: 14),
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(14),
                    decoration: BoxDecoration(
                      color: scheme.primary.withValues(alpha: 0.08),
                      borderRadius: BorderRadius.circular(14),
                    ),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              '${state.fmtUsd(item.rate)} / ${item.unit}',
                              style: Theme.of(context).textTheme.headlineSmall?.copyWith(color: scheme.primary),
                            ),
                            Text(state.fmtKhr(item.rate), style: Theme.of(context).textTheme.bodySmall),
                          ],
                        ),
                        Column(
                          crossAxisAlignment: CrossAxisAlignment.end,
                          children: [
                            Text('${item.available.round()} ${item.unit}', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
                            Text(state.tr('Available'), style: Theme.of(context).textTheme.bodySmall),
                          ],
                        ),
                      ],
                    ),
                  ),
                  const Divider(height: 28),
                  _InfoRow(icon: Icons.agriculture_outlined, label: state.tr('Farm'), value: '${item.farmName}${item.farmVerified ? ' ✓' : ''}'),
                  _InfoRow(icon: Icons.location_on_outlined, label: state.tr('Provinces'), value: item.province),
                  _InfoRow(icon: Icons.local_shipping_outlined, label: state.tr('Mode'), value: item.mode),
                  _InfoRow(icon: Icons.calendar_today_outlined, label: state.tr('Harvest Window'), value: '${item.harvestFrom} → ${item.harvestTo}'),
                  _InfoRow(icon: Icons.scale_outlined, label: state.tr('Minimum'), value: '${item.minimum.round()} ${item.unit} (step ${item.step.round()})'),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: () => showOfferSheet(context, item),
                  icon: const Icon(Icons.handshake_outlined),
                  label: Padding(
                    padding: const EdgeInsets.symmetric(vertical: 12),
                    child: Text(state.tr('Make Offer')),
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: FilledButton.icon(
                  onPressed: () => showReserveSheet(context, item),
                  icon: const Icon(Icons.shopping_bag_outlined),
                  label: Padding(
                    padding: const EdgeInsets.symmetric(vertical: 12),
                    child: Text(state.tr('Reserve')),
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _InfoRow extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;

  const _InfoRow({required this.icon, required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        children: [
          Icon(icon, size: 17, color: scheme.primary),
          const SizedBox(width: 10),
          Text(label, style: Theme.of(context).textTheme.bodySmall),
          const Spacer(),
          Flexible(
            child: Text(
              value,
              textAlign: TextAlign.end,
              style: const TextStyle(fontWeight: FontWeight.w600),
            ),
          ),
        ],
      ),
    );
  }
}
