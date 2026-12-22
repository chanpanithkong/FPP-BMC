import 'package:flutter/material.dart';

import '../core/app_state.dart';
import '../core/i18n.dart';
import '../core/theme.dart';
import '../models/models.dart';
import '../widgets/kf_widgets.dart';
import 'listing_detail_screen.dart';
import 'search_screen.dart';

class HomeScreen extends StatelessWidget {
  final void Function(String? province) onOpenBrowse;

  const HomeScreen({super.key, required this.onOpenBrowse});

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final sf = state.storefront;
    final scheme = Theme.of(context).colorScheme;

    return RefreshIndicator(
      onRefresh: () => state.loadStorefront(),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 14, 16, 28),
        children: [
          // Rich Emerald Branded Hero Card
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(22),
              gradient: const LinearGradient(
                colors: [KfColors.emeraldDark, KfColors.emerald, Color(0xFF1F8A6B)],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              boxShadow: [
                BoxShadow(
                  color: KfColors.emerald.withValues(alpha: 0.24),
                  blurRadius: 18,
                  offset: const Offset(0, 8),
                ),
              ],
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                      decoration: BoxDecoration(
                        color: Colors.white.withValues(alpha: 0.16),
                        borderRadius: BorderRadius.circular(999),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          const Icon(Icons.verified_rounded, size: 14, color: Color(0xFFFFE082)),
                          const SizedBox(width: 5),
                          Text(
                            state.tr('Verified Farm-to-Buyer Marketplace'),
                            style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: Colors.white),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Text(
                  sf?.operatorInfo.orgNameEn ?? state.tr('KampuFarm Marketplace'),
                  style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: Colors.white, letterSpacing: -0.4),
                ),
                const SizedBox(height: 6),
                Row(
                  children: [
                    const Icon(Icons.currency_exchange, size: 14, color: Color(0xFFD5F5EA)),
                    const SizedBox(width: 5),
                    Text(
                      state.exchangeRate == null ? state.tr('Exchange rate not set') : '\$1 USD = ${state.fmtKhr(1)}',
                      style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600, color: Color(0xFFD5F5EA)),
                    ),
                    const SizedBox(width: 10),
                    const Text('·', style: TextStyle(color: Colors.white54)),
                    const SizedBox(width: 10),
                    Flexible(
                      child: Text(
                        sf?.operatorInfo.address ?? 'Cambodia',
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontSize: 12.5, color: Color(0xFFD5F5EA)),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                InkWell(
                  onTap: () => onOpenBrowse(null),
                  borderRadius: BorderRadius.circular(14),
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(14),
                    ),
                    child: Row(
                      children: [
                        const Icon(Icons.search_rounded, size: 20, color: KfColors.emerald),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Text(
                            state.tr('Search crop, variety, province...'),
                            style: TextStyle(fontSize: 13.5, color: Colors.grey.shade600),
                          ),
                        ),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                          decoration: BoxDecoration(
                            color: KfColors.emerald.withValues(alpha: 0.12),
                            borderRadius: BorderRadius.circular(8),
                          ),
                          child: Text(
                            state.tr('Browse'),
                            style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700, color: KfColors.emerald),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),

          if (state.usingCachedStorefront) ...[
            const SizedBox(height: 12),
            Card(
              color: scheme.secondaryContainer,
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                child: Row(
                  children: [
                    Icon(Icons.cloud_off_rounded, size: 16, color: scheme.onSecondaryContainer),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        state.tr('Showing cached offline data'),
                        style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: scheme.onSecondaryContainer),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],

          if (state.storefrontError != null && !state.usingCachedStorefront) ...[
            const SizedBox(height: 12),
            Card(
              color: scheme.errorContainer,
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Row(
                  children: [
                    Icon(Icons.error_outline, size: 18, color: scheme.onErrorContainer),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Text(state.storefrontError!, style: TextStyle(color: scheme.onErrorContainer, fontSize: 12.5)),
                    ),
                  ],
                ),
              ),
            ),
          ],

          const SizedBox(height: 18),
          if (sf != null)
            GridView.count(
              crossAxisCount: 2,
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              mainAxisSpacing: 10,
              crossAxisSpacing: 10,
              childAspectRatio: 1.95,
              children: [
                _KpiTile(label: state.tr('Active Listings'), value: '${sf.stats.activeListings}', icon: Icons.storefront_rounded, accent: KfColors.emerald),
                _KpiTile(label: state.tr('Verified Farms'), value: '${sf.stats.verifiedFarms}', icon: Icons.verified_user_rounded, accent: const Color(0xFF1A65A3)),
                _KpiTile(label: state.tr('Active Crops'), value: '${sf.stats.activeCrops}', icon: Icons.eco_rounded, accent: KfColors.harvestGold),
                _KpiTile(label: state.tr('Provinces'), value: '${sf.stats.provincesCovered}', icon: Icons.map_rounded, accent: const Color(0xFF7B5EA7)),
              ],
            ),

          if ((sf?.trendingProvinces ?? []).isNotEmpty) ...[
            const SizedBox(height: 22),
            KfSectionHeader(
              title: state.tr('Active Producing Provinces'),
              actionLabel: state.tr('Browse'),
              onAction: () => onOpenBrowse(null),
            ),
            const SizedBox(height: 10),
            SizedBox(
              height: 82,
              child: ListView.separated(
                scrollDirection: Axis.horizontal,
                itemCount: sf!.trendingProvinces.length,
                separatorBuilder: (_, __) => const SizedBox(width: 10),
                itemBuilder: (context, i) {
                  final p = sf.trendingProvinces[i];
                  return InkWell(
                    borderRadius: BorderRadius.circular(18),
                    onTap: () => onOpenBrowse(p.province),
                    child: Card(
                      child: Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                        child: Row(
                          children: [
                            Container(
                              width: 38,
                              height: 38,
                              decoration: BoxDecoration(
                                color: scheme.primary.withValues(alpha: 0.1),
                                borderRadius: BorderRadius.circular(12),
                              ),
                              child: Icon(Icons.location_on_rounded, color: scheme.primary, size: 20),
                            ),
                            const SizedBox(width: 10),
                            Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              mainAxisAlignment: MainAxisAlignment.center,
                              children: [
                                Text(p.province, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13.5)),
                                const SizedBox(height: 2),
                                Text(
                                  '${p.listingCount} · ${p.availableKg.round()} kg',
                                  style: Theme.of(context).textTheme.bodySmall,
                                ),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ),
                  );
                },
              ),
            ),
          ],

          const SizedBox(height: 22),
          KfSectionHeader(
            title: state.tr('Live Produce Listings'),
            actionLabel: state.tr('Browse'),
            onAction: () => onOpenBrowse(null),
          ),
          const SizedBox(height: 10),
          if (state.loadingStorefront && sf == null)
            const Center(child: Padding(padding: EdgeInsets.all(28), child: CircularProgressIndicator()))
          else if ((sf?.listings ?? []).isEmpty)
            KfEmptyState(
              icon: Icons.storefront_outlined,
              title: state.tr('No records found'),
              actionLabel: state.tr('Browse'),
              onAction: () => state.loadStorefront(),
            )
          else
            ...sf!.listings.map((item) => ListingCard(item: item)),
        ],
      ),
    );
  }
}

class _KpiTile extends StatelessWidget {
  final String label;
  final String value;
  final IconData icon;
  final Color accent;

  const _KpiTile({required this.label, required this.value, required this.icon, required this.accent});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        child: Row(
          children: [
            Container(
              width: 40,
              height: 40,
              decoration: BoxDecoration(
                color: accent.withValues(alpha: 0.12),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Icon(icon, size: 20, color: accent),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    value,
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                          fontWeight: FontWeight.w800,
                          fontFeatures: const [FontFeature.tabularFigures()],
                        ),
                  ),
                  Text(
                    label,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(fontSize: 11.5),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class ListingCard extends StatelessWidget {
  final ListingItem item;

  const ListingCard({super.key, required this.item});

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final scheme = Theme.of(context).colorScheme;
    final cropLabel = state.lang == AppLang.km && item.cropNameKm.isNotEmpty ? item.cropNameKm : item.cropNameEn;

    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Card(
        child: InkWell(
          borderRadius: BorderRadius.circular(18),
          onTap: () => Navigator.of(context).push(
            MaterialPageRoute<void>(builder: (_) => ListingDetailScreen(item: item)),
          ),
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    KfCropAvatar(cropName: item.cropNameEn, size: 46),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              KfStatusPill(label: state.tr(item.stage), statusKey: item.stage),
                              const Spacer(),
                              Text(item.docNo, style: Theme.of(context).textTheme.bodySmall?.copyWith(fontSize: 11)),
                            ],
                          ),
                          const SizedBox(height: 6),
                          Text(item.headline, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w700, height: 1.25)),
                          const SizedBox(height: 3),
                          Text(
                            '$cropLabel · ${item.variety} · ${state.tr('Grade')} ${item.grade}',
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: [
                    KfMetaChip(icon: Icons.location_on_outlined, text: item.province),
                    KfMetaChip(icon: Icons.calendar_today_outlined, text: item.harvestFrom),
                    KfMetaChip(
                      icon: item.farmVerified ? Icons.verified_rounded : Icons.agriculture_outlined,
                      text: item.farmName,
                    ),
                  ],
                ),
                const Divider(height: 22),
                Row(
                  crossAxisAlignment: CrossAxisAlignment.center,
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            '${state.fmtUsd(item.rate)} / ${item.unit}',
                            style: TextStyle(
                              fontSize: 17,
                              fontWeight: FontWeight.w800,
                              color: scheme.primary,
                              fontFeatures: const [FontFeature.tabularFigures()],
                            ),
                          ),
                          Text(
                            [state.fmtKhr(item.rate), '${item.available.round()} ${item.unit}'].where((s) => s.isNotEmpty).join(' · '),
                            style: Theme.of(context).textTheme.bodySmall?.copyWith(fontSize: 11.5),
                          ),
                        ],
                      ),
                    ),
                    OutlinedButton(
                      onPressed: () => showOfferSheet(context, item),
                      style: OutlinedButton.styleFrom(visualDensity: VisualDensity.compact),
                      child: Text(state.tr('Make Offer')),
                    ),
                    const SizedBox(width: 8),
                    FilledButton(
                      onPressed: () => showReserveSheet(context, item),
                      style: FilledButton.styleFrom(visualDensity: VisualDensity.compact),
                      child: Text(state.tr('Reserve')),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
