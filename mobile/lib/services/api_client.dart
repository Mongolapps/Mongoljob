import 'dart:convert';

import 'package:http/http.dart' as http;

import '../models/job.dart';
import '../config/app_config.dart';
import 'session_store.dart';

class ApiException implements Exception {
  const ApiException(this.message);

  final String message;

  @override
  String toString() => message;
}

class ApiClient {
  ApiClient({
    http.Client? client,
    String? baseUrl,
  })  : _client = client ?? http.Client(),
        baseUrl = (baseUrl == null
                ? AppConfig.validatedApiBaseUri.toString()
                : baseUrl.trim())
            .replaceAll(RegExp(r'/$'), '');

  final http.Client _client;
  final String baseUrl;
  final SessionStore _session = const SessionStore();

  Future<Map<String, String>> _headers({bool authenticated = false}) async {
    final headers = <String, String>{'Content-Type': 'application/json'};
    if (authenticated) {
      final token = await _session.readToken();
      if (token == null) throw const ApiException('Дахин нэвтэрнэ үү.');
      headers['Authorization'] = 'Bearer $token';
    }
    return headers;
  }

  Future<Map<String, dynamic>> _decode(http.Response response) async {
    Map<String, dynamic> body;
    try {
      final decoded = response.bodyBytes.isEmpty
          ? <String, dynamic>{}
          : jsonDecode(utf8.decode(response.bodyBytes));
      body = decoded is Map<String, dynamic>
          ? decoded
          : <String, dynamic>{'detail': decoded};
    } on FormatException {
      body = const <String, dynamic>{};
    }
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw ApiException(_errorMessage(body['detail']));
    }
    return body;
  }

  String _errorMessage(dynamic detail) {
    if (detail is String && detail.trim().isNotEmpty) return detail;

    if (detail is List) {
      final messages = detail.map((item) {
        if (item is Map) {
          final location = item['loc'];
          final field = location is List && location.isNotEmpty
              ? location.last.toString()
              : '';
          final message = item['msg']?.toString() ?? '';
          if (field.isNotEmpty && message.isNotEmpty) return '$field: $message';
          if (message.isNotEmpty) return message;
        }
        return item.toString();
      }).where((message) => message.trim().isNotEmpty).join('\n');

      if (messages.isNotEmpty) return messages;
    }

    if (detail is Map) {
      final message = detail['message'] ?? detail['msg'];
      if (message != null && message.toString().trim().isNotEmpty) {
        return message.toString();
      }
    }

    return 'Серверийн алдаа гарлаа. Дахин оролдоно уу.';
  }

  Future<void> requestLoginCode(int telegramId) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/v1/auth/request'),
      headers: await _headers(),
      body: jsonEncode({'telegram_id': telegramId}),
    );
    await _decode(response);
  }

  Future<String> verifyLoginCode(int telegramId, String code) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/v1/auth/verify'),
      headers: await _headers(),
      body: jsonEncode({'telegram_id': telegramId, 'code': code}),
    );
    final body = await _decode(response);
    return body['access_token'] as String;
  }

  Future<void> logout() async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/v1/auth/logout'),
      headers: await _headers(authenticated: true),
    );
    await _decode(response);
  }

  Future<Map<String, dynamic>> saveSeeker(Map<String, dynamic> data) async {
    final response = await _client.put(
      Uri.parse('$baseUrl/api/v1/me/seeker'),
      headers: await _headers(authenticated: true),
      body: jsonEncode(data),
    );
    return _decode(response);
  }

  Future<Map<String, dynamic>> saveBusiness(Map<String, dynamic> data) async {
    final response = await _client.put(
      Uri.parse('$baseUrl/api/v1/me/business'),
      headers: await _headers(authenticated: true),
      body: jsonEncode(data),
    );
    return _decode(response);
  }

  Future<Map<String, dynamic>> createJob(Map<String, dynamic> data) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/v1/me/jobs'),
      headers: await _headers(authenticated: true),
      body: jsonEncode(data),
    );
    return _decode(response);
  }

  Future<Map<String, dynamic>> createMatch(int jobId) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/v1/jobs/$jobId/matches'),
      headers: await _headers(authenticated: true),
    );
    return _decode(response);
  }

  Future<List<Job>> fetchJobs({
    String? jobType,
    String? category,
    String? search,
  }) async {
    final query = <String, String>{};
    if (jobType != null) query['job_type'] = jobType;
    if (category != null) query['category'] = category;
    if (search != null && search.trim().length >= 2) {
      query['search'] = search.trim();
    }
    final uri = Uri.parse('$baseUrl/api/v1/jobs').replace(queryParameters: query);
    final response = await _client.get(uri).timeout(const Duration(seconds: 12));
    if (response.statusCode != 200) {
      throw const ApiException('Ажлын заруудыг татаж чадсангүй.');
    }
    final body = await _decode(response);
    final items = body['items'] as List<dynamic>? ?? const [];
    return items
        .map((item) => Job.fromJson(item as Map<String, dynamic>))
        .toList(growable: false);
  }
}
