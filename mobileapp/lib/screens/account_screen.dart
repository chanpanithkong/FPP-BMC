import 'package:flutter/material.dart';

import '../core/app_state.dart';
import '../core/i18n.dart';
import '../core/theme.dart';
import '../widgets/kf_widgets.dart';
import 'login_screen.dart';

class AccountScreen extends StatefulWidget {
  const AccountScreen({super.key});

  @override
  State<AccountScreen> createState() => _AccountScreenState();
}

class _AccountScreenState extends State<AccountScreen> {
  final _urlCtrl = TextEditingController();
  bool _syncedUrl = false;

  @override
  void dispose() {
    _urlCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    if (!_syncedUrl) {
      _urlCtrl.text = state.api.baseUrl;
      _syncedUrl = true;
    }

    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 28),
      children: [
        if (state.user != null)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(18),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Container(
                        width: 52,
                        height: 52,
                        decoration: BoxDecoration(
                          gradient: const LinearGradient(colors: [KfColors.emeraldDark, KfColors.emerald]),
                          borderRadius: BorderRadius.circular(16),
                        ),
                        child: Center(
                          child: Text(
                            state.user!.fullNameEn.isNotEmpty ? state.user!.fullNameEn[0].toUpperCase() : 'K',
                            style: const TextStyle(color: Colors.white, fontSize: 22, fontWeight: FontWeight.w800),
                          ),
                        ),
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(state.user!.fullNameEn, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
                            const SizedBox(height: 4),
                            KfStatusPill(label: state.user!.roleNameEn, statusKey: 'ACTIVE'),
                          ],
                        ),
                      ),
                    ],
                  ),
                  if (state.orgs.isNotEmpty) ...[
                    const SizedBox(height: 16),
                    DropdownButtonFormField<String>(
                      initialValue: state.api.orgId ?? state.user!.organizationId ?? '',
                      decoration: InputDecoration(
                        labelText: state.tr('Active Organization'),
                        prefixIcon: const Icon(Icons.business_outlined, size: 18),
                      ),
                      items: state.orgs
                          .map((o) => DropdownMenuItem(value: o.id, child: Text(o.nameEn, overflow: TextOverflow.ellipsis)))
                          .toList(),
                      onChanged: (v) {
                        if (v != null && v.isNotEmpty) state.setActiveOrg(v);
                      },
                    ),
                  ],
                  const SizedBox(height: 16),
                  SizedBox(
                    width: double.infinity,
                    child: OutlinedButton.icon(
                      onPressed: () => state.logout(),
                      icon: const Icon(Icons.logout_rounded),
                      label: Text(state.tr('Sign Out')),
                    ),
                  ),
                ],
              ),
            ),
          )
        else
          KfEmptyState(
            icon: Icons.person_outline_rounded,
            title: state.tr('Sign In'),
            subtitle: state.tr('Sign in to manage reservations, orders, and shipments.'),
            actionLabel: state.tr('Sign In'),
            onAction: () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const LoginScreen())),
          ),
        const SizedBox(height: 16),
        Card(
          child: Column(
            children: [
              ListTile(
                leading: const Icon(Icons.language_rounded),
                title: Text(state.tr('Language'), style: const TextStyle(fontWeight: FontWeight.w600)),
                trailing: DropdownButton<AppLang>(
                  value: state.lang,
                  underline: const SizedBox.shrink(),
                  items: AppLang.values
                      .map(
                        (l) => DropdownMenuItem(
                          value: l,
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              CountryFlag(lang: l),
                              const SizedBox(width: 8),
                              Text(l.nativeLabel),
                            ],
                          ),
                        ),
                      )
                      .toList(),
                  onChanged: (v) {
                    if (v != null) state.setLang(v);
                  },
                ),
              ),
              const Divider(height: 1),
              SwitchListTile(
                secondary: Icon(state.darkMode ? Icons.dark_mode_rounded : Icons.light_mode_rounded),
                title: Text(state.tr('Dark Mode'), style: const TextStyle(fontWeight: FontWeight.w600)),
                value: state.darkMode,
                onChanged: (v) => state.setDarkMode(v),
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.dns_outlined, size: 18),
                    const SizedBox(width: 8),
                    Text(state.tr('Backend API URL'), style: const TextStyle(fontWeight: FontWeight.w700)),
                  ],
                ),
                const SizedBox(height: 10),
                TextField(controller: _urlCtrl),
                const SizedBox(height: 12),
                Align(
                  alignment: Alignment.centerRight,
                  child: FilledButton.icon(
                    onPressed: () async {
                      await state.setApiBaseUrl(_urlCtrl.text);
                      if (context.mounted) {
                        ScaffoldMessenger.of(context).showSnackBar(
                          SnackBar(content: Text('${state.tr('Save')}: ${state.api.baseUrl}')),
                        );
                      }
                    },
                    icon: const Icon(Icons.check_rounded, size: 17),
                    label: Text(state.tr('Save')),
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}
