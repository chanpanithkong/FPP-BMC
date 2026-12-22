import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../models/models.dart';
import 'api_client.dart';
import 'i18n.dart';

class AppState extends ChangeNotifier {
  final ApiClient api = ApiClient();

  bool initialized = false;
  bool darkMode = false;
  AppLang lang = AppLang.km; // Khmer first (SRS 12.4)
  UserProfile? user;
  List<OrgOption> orgs = [];
  StorefrontData? storefront;
  bool loadingStorefront = false;
  String? storefrontError;
  bool usingCachedStorefront = false;
  int unreadNotifications = 0;

  String tr(String key) => I18n.tr(key, lang);

  /// Null when no rate is in force: an old rate is never shown (LOC-06).
  double? get exchangeRate => storefront?.operatorInfo.exchangeRateKhr;

  String fmtUsd(num amount) => NumberFormat.currency(locale: 'en_US', symbol: r'$').format(amount);

  String fmtKhr(num usd) {
    final rate = exchangeRate;
    if (rate == null) return '';
    final rounded = ((usd * rate) / 100).round() * 100;
    return '៛${NumberFormat('#,##0', 'en_US').format(rounded)}';
  }

  Future<void> bootstrap() async {
    await api.init();
    final prefs = await SharedPreferences.getInstance();
    darkMode = prefs.getBool('kf_mobile_dark') ?? false;
    final savedLang = prefs.getString('kf_mobile_lang') ?? 'km';
    lang = AppLang.values.firstWhere((e) => e.code == savedLang, orElse: () => AppLang.km);
    // Load cached storefront immediately for low-signal rural networks
    final cachedSf = prefs.getString('kf_mobile_storefront_cache');
    if (cachedSf != null && cachedSf.isNotEmpty) {
      try {
        storefront = StorefrontData.fromJson(jsonDecode(cachedSf) as Map<String, dynamic>);
        usingCachedStorefront = true;
      } catch (_) {}
    }
    if (api.accessToken != null) {
      await refreshProfile();
    }
    initialized = true;
    notifyListeners();
    await loadStorefront();
  }

  Future<void> loadStorefront({String? q, String? cropId, String? province, String? stage}) async {
    loadingStorefront = true;
    storefrontError = null;
    notifyListeners();
    try {
      final params = <String, String>{'limit': '30'};
      if (q != null && q.trim().isNotEmpty) params['q'] = q.trim();
      if (cropId != null && cropId.isNotEmpty) params['crop_id'] = cropId;
      if (province != null && province.isNotEmpty) params['province'] = province;
      if (stage != null && stage.isNotEmpty) params['stage'] = stage;
      final qs = Uri(queryParameters: params).query;
      final data = await api.get('/public/storefront?$qs') as Map<String, dynamic>;
      storefront = StorefrontData.fromJson(data);
      usingCachedStorefront = false;
      if ((q == null || q.trim().isEmpty) && (cropId == null || cropId.isEmpty) && (province == null || province.isEmpty) && (stage == null || stage.isEmpty)) {
        final prefs = await SharedPreferences.getInstance();
        await prefs.setString('kf_mobile_storefront_cache', jsonEncode(data));
      }
    } catch (e) {
      storefrontError = e.toString();
      if (storefront != null) usingCachedStorefront = true;
    } finally {
      loadingStorefront = false;
      notifyListeners();
    }
  }

  Future<void> refreshProfile() async {
    try {
      final me = await api.get('/auth/me') as Map<String, dynamic>;
      user = UserProfile.fromJson(me);
      final mine = await api.get('/memberships/mine');
      if (mine is List) {
        orgs = mine.map((e) => OrgOption.fromJson(e as Map<String, dynamic>)).toList();
      }
      await refreshUnreadCount();
    } catch (e) {
      // A weak network does not sign anybody out.
      if (e is ApiException && (e.statusCode == 0 || e.statusCode >= 500)) return;
      await api.clearTokens();
      user = null;
      orgs = [];
      unreadNotifications = 0;
    }
    notifyListeners();
  }

  Future<void> refreshUnreadCount() async {
    if (user == null) {
      unreadNotifications = 0;
      return;
    }
    try {
      final res = await api.get('/notifications?limit=1') as Map<String, dynamic>;
      unreadNotifications = (res['unread'] as num?)?.toInt() ?? 0;
      notifyListeners();
    } catch (_) {}
  }

  /// Returns true when TOTP MFA code is required.
  Future<bool> login(String username, String password, {String? totpCode}) async {
    final payload = <String, dynamic>{'username': username.trim(), 'password': password};
    if (totpCode != null && totpCode.trim().isNotEmpty) {
      payload['totp_code'] = totpCode.trim();
    }
    final res = await api.post('/auth/login', payload) as Map<String, dynamic>;
    if (res['mfa_required'] == true) {
      return true;
    }
    final access = res['access_token']?.toString();
    final refresh = res['refresh_token']?.toString();
    if (access != null && access.isNotEmpty) {
      await api.setTokens(access, refresh);
      await refreshProfile();
    }
    return false;
  }

  Future<void> logout() async {
    try {
      await api.post('/auth/logout');
    } catch (_) {}
    await api.clearTokens();
    user = null;
    orgs = [];
    unreadNotifications = 0;
    notifyListeners();
  }

  Future<void> setActiveOrg(String? orgId) async {
    await api.setOrgId(orgId);
    await refreshProfile();
  }

  Future<void> setLang(AppLang next) async {
    lang = next;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('kf_mobile_lang', next.code);
    notifyListeners();
    if (user != null) {
      try {
        await api.patch('/auth/me/language', {'preferred_lang': next.code});
      } catch (_) {}
    }
  }

  Future<void> setDarkMode(bool value) async {
    darkMode = value;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool('kf_mobile_dark', value);
    notifyListeners();
  }

  Future<void> setApiBaseUrl(String url) async {
    await api.setBaseUrl(url);
    notifyListeners();
    await loadStorefront();
  }
}

class AppScope extends InheritedNotifier<AppState> {
  const AppScope({super.key, required AppState state, required super.child}) : super(notifier: state);

  static AppState of(BuildContext context) {
    final scope = context.dependOnInheritedWidgetOfExactType<AppScope>();
    assert(scope != null, 'AppScope not found in widget tree');
    return scope!.notifier!;
  }
}
