import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

/// Thin REST client against the Sales CRM FastAPI backend.
class ApiClient {
  ApiClient({
    String? baseUrl,
    this.token,
  }) : baseUrl = baseUrl ??
            const String.fromEnvironment(
              'API_BASE_URL',
              defaultValue: 'http://10.0.2.2:8002',
            );

  final String baseUrl;
  String? token;

  Uri _uri(String path, [Map<String, String>? query]) {
    return Uri.parse('$baseUrl$path').replace(queryParameters: query);
  }

  Map<String, String> get _headers {
    final headers = <String, String>{'Content-Type': 'application/json'};
    if (token != null && token!.isNotEmpty) {
      headers['Authorization'] = 'Bearer $token';
    }
    return headers;
  }

  Future<http.Response> _send(Future<http.Response> Function() run) async {
    try {
      return await run().timeout(const Duration(seconds: 20));
    } on SocketException {
      throw ApiException(
        'Network unavailable. Check API_BASE_URL and connectivity.',
        statusCode: 0,
        isNetwork: true,
      );
    } on TimeoutException {
      throw ApiException(
        'Request timed out. Try again.',
        statusCode: 0,
        isNetwork: true,
      );
    } on http.ClientException catch (e) {
      throw ApiException(
        'Network error: ${e.message}',
        statusCode: 0,
        isNetwork: true,
      );
    }
  }

  void _throwIfError(http.Response res, Map<String, dynamic> body) {
    if (res.statusCode < 400) return;
    final code = body['error'] is Map ? body['error']['code'] : null;
    final message = _errorMessage(body, res.statusCode);
    throw ApiException(
      message,
      statusCode: res.statusCode,
      code: code is String ? code : null,
      isUnauthorized: res.statusCode == 401,
      isSessionExpired: res.statusCode == 401 && code == 'token_expired',
    );
  }

  Future<Map<String, dynamic>> demoLogin(String email, String password) async {
    final res = await _send(
      () => http.post(
        _uri('/api/v1/auth/demo-login'),
        headers: _headers,
        body: jsonEncode({'email': email, 'password': password}),
      ),
    );
    final body = _decode(res);
    _throwIfError(res, body);
    token = body['access_token'] as String?;
    return body;
  }

  Future<List<Map<String, dynamic>>> listTasks({String? status}) async {
    final res = await _send(
      () => http.get(
        _uri('/api/v1/tasks', {
          if (status != null) 'status': status,
          'page_size': '50',
        }),
        headers: _headers,
      ),
    );
    final body = _decode(res);
    _throwIfError(res, body);
    final items = (body['items'] as List<dynamic>? ?? [])
        .cast<Map<String, dynamic>>();
    return items;
  }

  Future<Map<String, dynamic>> listPipelines() async {
    final res = await _send(
      () => http.get(_uri('/api/v1/pipelines'), headers: _headers),
    );
    final body = _decode(res);
    _throwIfError(res, body);
    return body;
  }

  Future<Map<String, dynamic>> getPipelineBoard(String pipelineId) async {
    final res = await _send(
      () => http.get(
        _uri('/api/v1/pipelines/$pipelineId/board'),
        headers: _headers,
      ),
    );
    final body = _decode(res);
    _throwIfError(res, body);
    return body;
  }

  Future<Map<String, dynamic>> createLead({
    required String title,
    String? notes,
  }) async {
    final res = await _send(
      () => http.post(
        _uri('/api/v1/leads'),
        headers: _headers,
        body: jsonEncode({
          'title': title,
          'status': 'new',
          if (notes != null && notes.isNotEmpty) 'notes': notes,
        }),
      ),
    );
    final body = _decode(res);
    _throwIfError(res, body);
    return body;
  }

  Future<List<Map<String, dynamic>>> listLeads() async {
    final res = await _send(
      () => http.get(
        _uri('/api/v1/leads', {'page_size': '25'}),
        headers: _headers,
      ),
    );
    final body = _decode(res);
    _throwIfError(res, body);
    return (body['items'] as List<dynamic>? ?? [])
        .cast<Map<String, dynamic>>();
  }

  Future<List<Map<String, dynamic>>> listDeals({int pageSize = 50}) async {
    final res = await _send(
      () => http.get(
        _uri('/api/v1/deals', {'page_size': '$pageSize'}),
        headers: _headers,
      ),
    );
    final body = _decode(res);
    _throwIfError(res, body);
    return (body['items'] as List<dynamic>? ?? [])
        .cast<Map<String, dynamic>>();
  }

  Future<Map<String, dynamic>> getDeal(String dealId) async {
    final res = await _send(
      () => http.get(
        _uri('/api/v1/deals/$dealId'),
        headers: _headers,
      ),
    );
    final body = _decode(res);
    _throwIfError(res, body);
    return body;
  }

  Future<Map<String, dynamic>> updateDealStage({
    required String dealId,
    required String stageId,
    bool confirmWonLost = false,
    String? wonReason,
    String? lostReason,
  }) async {
    final res = await _send(
      () => http.patch(
        _uri('/api/v1/deals/$dealId/stage'),
        headers: _headers,
        body: jsonEncode({
          'stage_id': stageId,
          'confirm_won_lost': confirmWonLost,
          if (wonReason != null && wonReason.isNotEmpty) 'won_reason': wonReason,
          if (lostReason != null && lostReason.isNotEmpty)
            'lost_reason': lostReason,
        }),
      ),
    );
    final body = _decode(res);
    _throwIfError(res, body);
    return body;
  }

  Future<List<Map<String, dynamic>>> listActivities({
    String? dealId,
    bool chronological = true,
  }) async {
    final res = await _send(
      () => http.get(
        _uri('/api/v1/activities', {
          if (dealId != null) 'deal_id': dealId,
          'chronological': '$chronological',
          'page_size': '50',
        }),
        headers: _headers,
      ),
    );
    final body = _decode(res);
    _throwIfError(res, body);
    return (body['items'] as List<dynamic>? ?? [])
        .cast<Map<String, dynamic>>();
  }

  Future<Map<String, dynamic>> createActivity({
    required String activityType,
    required String subject,
    String? body,
    String? dealId,
    String? leadId,
    String? contactId,
  }) async {
    final res = await _send(
      () => http.post(
        _uri('/api/v1/activities'),
        headers: _headers,
        body: jsonEncode({
          'activity_type': activityType,
          'subject': subject,
          if (body != null && body.isNotEmpty) 'body': body,
          if (dealId != null) 'deal_id': dealId,
          if (leadId != null) 'lead_id': leadId,
          if (contactId != null) 'contact_id': contactId,
        }),
      ),
    );
    final decoded = _decode(res);
    _throwIfError(res, decoded);
    return decoded;
  }

  Future<Map<String, dynamic>> createTask({
    required String title,
    String? description,
    String? dueAt,
    String priority = 'medium',
    String? dealId,
    String? leadId,
    String? contactId,
  }) async {
    final res = await _send(
      () => http.post(
        _uri('/api/v1/tasks'),
        headers: _headers,
        body: jsonEncode({
          'title': title,
          'priority': priority,
          if (description != null && description.isNotEmpty)
            'description': description,
          if (dueAt != null) 'due_at': dueAt,
          if (dealId != null) 'deal_id': dealId,
          if (leadId != null) 'lead_id': leadId,
          if (contactId != null) 'contact_id': contactId,
        }),
      ),
    );
    final decoded = _decode(res);
    _throwIfError(res, decoded);
    return decoded;
  }

  Map<String, dynamic> _decode(http.Response res) {
    if (res.body.isEmpty) return <String, dynamic>{};
    final decoded = jsonDecode(res.body);
    if (decoded is Map<String, dynamic>) return decoded;
    return <String, dynamic>{'data': decoded};
  }

  String _errorMessage(Map<String, dynamic> body, int status) {
    final error = body['error'];
    if (error is Map && error['message'] is String) {
      final msg = error['message'] as String;
      if (status == 401) {
        return 'Session expired or unauthorized. Sign in again. ($msg)';
      }
      return msg;
    }
    if (status == 401) {
      return 'Session expired or unauthorized. Sign in again.';
    }
    return 'Request failed ($status)';
  }
}

class ApiException implements Exception {
  ApiException(
    this.message, {
    this.statusCode,
    this.code,
    this.isUnauthorized = false,
    this.isSessionExpired = false,
    this.isNetwork = false,
  });

  final String message;
  final int? statusCode;
  final String? code;
  final bool isUnauthorized;
  final bool isSessionExpired;
  final bool isNetwork;

  @override
  String toString() => message;
}
