import 'dart:convert';
import 'dart:math';

import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

import 'config.dart';

class ApiException implements Exception {
  final int statusCode;
  final String code;
  final String message;

  ApiException(this.statusCode, this.code, this.message);

  @override
  String toString() => message;
}

class ApiClient {
  static const _kAccess = 'kf_mobile_access_token';
  static const _kRefresh = 'kf_mobile_refresh_token';
  static const _kOrg = 'kf_mobile_org_id';
  static const _kBaseUrl = 'kf_mobile_api_url';

  String baseUrl = AppConfig.defaultApiBaseUrl;
  String? _accessToken;
  String? _refreshToken;
  String? _orgId;

  String? get accessToken => _accessToken;
  String? get orgId => _orgId;

  Future<void> init() async {
    final prefs = await SharedPreferences.getInstance();
    _accessToken = prefs.getString(_kAccess);
    _refreshToken = prefs.getString(_kRefresh);
    _orgId = prefs.getString(_kOrg);
    final savedUrl = prefs.getString(_kBaseUrl);
    if (savedUrl != null && savedUrl.trim().isNotEmpty) {
      baseUrl = savedUrl.trim();
    }
  }

  Future<void> setBaseUrl(String url) async {
    baseUrl = url.trim().replaceAll(RegExp(r'/+$'), '');
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_kBaseUrl, baseUrl);
  }

  Future<void> setTokens(String access, String? refresh) async {
    _accessToken = access;
    if (refresh != null) _refreshToken = refresh;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_kAccess, access);
    if (refresh != null) await prefs.setString(_kRefresh, refresh);
  }

  Future<void> setOrgId(String? orgId) async {
    _orgId = orgId;
    final prefs = await SharedPreferences.getInstance();
    if (orgId == null || orgId.isEmpty) {
      await prefs.remove(_kOrg);
    } else {
      await prefs.setString(_kOrg, orgId);
    }
  }

  Future<void> clearTokens() async {
    _accessToken = null;
    _refreshToken = null;
    _orgId = null;
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_kAccess);
    await prefs.remove(_kRefresh);
    await prefs.remove(_kOrg);
  }

  String _idempotencyKey() {
    final rnd = Random.secure();
    final bytes = List<int>.generate(16, (_) => rnd.nextInt(256));
    return bytes.map((b) => b.toRadixString(16).padLeft(2, '0')).join();
  }

  Map<String, String> _headers({bool isMutating = false}) {
    final h = <String, String>{'Content-Type': 'application/json'};
    if (_accessToken != null && _accessToken!.isNotEmpty) {
      h['Authorization'] = 'Bearer $_accessToken';
    }
    if (_orgId != null && _orgId!.isNotEmpty) {
      h['X-Org-Id'] = _orgId!;
    }
    if (isMutating) {
      h['Idempotency-Key'] = _idempotencyKey();
    }
    return h;
  }

  Future<bool> _tryRefresh() async {
    if (_refreshToken == null || _refreshToken!.isEmpty) return false;
    try {
      final res = await http.post(
        Uri.parse('$baseUrl/auth/refresh'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'refresh_token': _refreshToken}),
      );
      if (res.statusCode != 200) return false;
      final body = jsonDecode(res.body) as Map<String, dynamic>;
      final data = body['data'] as Map<String, dynamic>?;
      final newAccess = data?['access_token']?.toString();
      final newRefresh = data?['refresh_token']?.toString();
      if (newAccess != null && newAccess.isNotEmpty) {
        await setTokens(newAccess, newRefresh);
        return true;
      }
      return false;
    } catch (_) {
      return false;
    }
  }

  Future<dynamic> request(
    String method,
    String path, {
    Map<String, dynamic>? body,
    bool retry = true,
  }) async {
    final uri = Uri.parse('$baseUrl$path');
    final isMutating = method != 'GET';
    final headers = _headers(isMutating: isMutating);
    http.Response res;

    try {
      if (method == 'GET') {
        res = await http.get(uri, headers: headers).timeout(const Duration(seconds: 15));
      } else if (method == 'POST') {
        res = await http.post(uri, headers: headers, body: jsonEncode(body ?? {})).timeout(const Duration(seconds: 15));
      } else if (method == 'PATCH') {
        res = await http.patch(uri, headers: headers, body: jsonEncode(body ?? {})).timeout(const Duration(seconds: 15));
      } else {
        throw ApiException(0, 'ERR_METHOD', 'Unsupported HTTP method: $method');
      }
    } catch (e) {
      if (e is ApiException) rethrow;
      throw ApiException(0, 'ERR_NETWORK', 'Cannot connect to $baseUrl. Check server URL and network.');
    }

    if (res.statusCode == 401 && retry && !path.startsWith('/auth/login')) {
      if (await _tryRefresh()) {
        return request(method, path, body: body, retry: false);
      }
      await clearTokens();
    }

    Map<String, dynamic> decoded = {};
    if (res.body.isNotEmpty) {
      try {
        decoded = jsonDecode(res.body) as Map<String, dynamic>;
      } catch (_) {
        throw ApiException(res.statusCode, 'ERR_PARSE', 'Unexpected response from server');
      }
    }

    if (res.statusCode < 200 || res.statusCode >= 300) {
      final err = decoded['error'] as Map<String, dynamic>?;
      throw ApiException(
        res.statusCode,
        (err?['code'] ?? 'ERR_API').toString(),
        (err?['message'] ?? 'Request failed (${res.statusCode})').toString(),
      );
    }

    return decoded.containsKey('data') ? decoded['data'] : decoded;
  }

  Future<dynamic> get(String path) => request('GET', path);
  Future<dynamic> post(String path, [Map<String, dynamic>? body]) => request('POST', path, body: body);
  Future<dynamic> patch(String path, [Map<String, dynamic>? body]) => request('PATCH', path, body: body);

  /// Upload a photo/document via POST /evidence and return its `evidence:<uuid>` ref.
  Future<String> uploadEvidence(List<int> bytes, String filename, {String purpose = 'EVIDENCE'}) async {
    final uri = Uri.parse('$baseUrl/evidence');
    final req = http.MultipartRequest('POST', uri);
    if (_accessToken != null && _accessToken!.isNotEmpty) {
      req.headers['Authorization'] = 'Bearer $_accessToken';
    }
    if (_orgId != null && _orgId!.isNotEmpty) {
      req.headers['X-Org-Id'] = _orgId!;
    }
    req.fields['purpose'] = purpose;
    req.files.add(http.MultipartFile.fromBytes('file', bytes, filename: filename));

    final streamed = await req.send().timeout(const Duration(seconds: 25));
    final body = await streamed.stream.bytesToString();
    final decoded = body.isNotEmpty ? (jsonDecode(body) as Map<String, dynamic>) : <String, dynamic>{};
    if (streamed.statusCode < 200 || streamed.statusCode >= 300) {
      final err = decoded['error'] as Map<String, dynamic>?;
      throw ApiException(
        streamed.statusCode,
        (err?['code'] ?? 'ERR_UPLOAD').toString(),
        (err?['message'] ?? 'Upload failed (${streamed.statusCode})').toString(),
      );
    }
    final data = decoded['data'] as Map<String, dynamic>?;
    return (data?['ref'] ?? '').toString();
  }
}
