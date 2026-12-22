import 'package:flutter/material.dart';

import '../core/app_state.dart';
import 'account_screen.dart';
import 'home_screen.dart';
import 'notifications_screen.dart';
import 'prices_screen.dart';
import 'search_screen.dart';
import 'trades_screen.dart';

class MainShell extends StatefulWidget {
  const MainShell({super.key});

  @override
  State<MainShell> createState() => _MainShellState();
}

class _MainShellState extends State<MainShell> {
  int _index = 0;
  String? _selectedProvince;

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final titles = [
      state.tr('Marketplace'),
      state.tr('Browse Produce'),
      state.tr('Market Prices & Auctions'),
      state.tr('My Trades'),
      state.tr('Account'),
    ];

    final pages = [
      HomeScreen(
        onOpenBrowse: (province) {
          setState(() {
            _selectedProvince = province;
            _index = 1;
          });
        },
      ),
      SearchScreen(initialProvince: _selectedProvince),
      const PricesScreen(),
      const TradesScreen(),
      const AccountScreen(),
    ];

    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            Container(
              width: 34,
              height: 34,
              decoration: BoxDecoration(
                color: Theme.of(context).colorScheme.primary,
                borderRadius: BorderRadius.circular(10),
              ),
              child: const Icon(Icons.eco_rounded, color: Colors.white, size: 20),
            ),
            const SizedBox(width: 10),
            Flexible(child: Text(titles[_index], overflow: TextOverflow.ellipsis)),
          ],
        ),
        actions: [
          if (state.user != null)
            IconButton(
              tooltip: state.tr('Notifications'),
              onPressed: () => Navigator.of(context).push(
                MaterialPageRoute<void>(builder: (_) => const NotificationsScreen()),
              ),
              icon: Badge(
                isLabelVisible: state.unreadNotifications > 0,
                label: Text('${state.unreadNotifications}'),
                child: const Icon(Icons.notifications_outlined),
              ),
            ),
        ],
      ),
      body: IndexedStack(index: _index, children: pages),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: [
          NavigationDestination(icon: const Icon(Icons.storefront_outlined), selectedIcon: const Icon(Icons.storefront), label: state.tr('Marketplace')),
          NavigationDestination(icon: const Icon(Icons.search_outlined), selectedIcon: const Icon(Icons.search), label: state.tr('Browse')),
          NavigationDestination(icon: const Icon(Icons.trending_up_outlined), selectedIcon: const Icon(Icons.trending_up), label: state.tr('Prices')),
          NavigationDestination(icon: const Icon(Icons.inventory_2_outlined), selectedIcon: const Icon(Icons.inventory_2), label: state.tr('Trades')),
          NavigationDestination(icon: const Icon(Icons.person_outline), selectedIcon: const Icon(Icons.person), label: state.tr('Account')),
        ],
      ),
    );
  }
}
