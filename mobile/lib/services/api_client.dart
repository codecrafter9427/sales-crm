import 'dart:convert';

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

  Future<Map<String, dynamic>> demoLogin(String email, String password) async {
    final res = await http.post(
      _uri('/api/v1/auth/demo-login'),
      headers: _headers,
      body: jsonEncode({'email': email, 'password': password}),
    );
    final body = _decode(res);
    if (res.statusCode >= 400) {
      throw ApiException(_errorMessage(body, res.statusCode));
    }
    token = body['access_token'] as String?;
    return body;
  }

  Future<List<Map<String, dynamic>>> listTasks({String? status}) async {
    final res = await http.get(
      _uri('/api/v1/tasks', {
        if (status != null) 'status': status,
        'page_size': '50',
      }),
      headers: _headers,
    );
    final body = _decode(res);
    if (res.statusCode >= 400) {
      throw ApiException(_errorMessage(body, res.statusCode));
    }
    final items = (body['items'] as List<dynamic>? ?? [])
        .cast<Map<String, dynamic>>();
    return items;
  }

  Future<Map<String, dynamic>> listPipelines() async {
    final res = await http.get(_uri('/api/v1/pipelines'), headers: _headers);
    final body = _decode(res);
    if (res.statusCode >= 400) {
      throw ApiException(_errorMessage(body, res.statusCode));
    }
    return body;
  }

  Future<Map<String, dynamic>> getPipelineBoard(String pipelineId) async {
    final res = await http.get(
      _uri('/api/v1/pipelines/$pipelineId/board'),
      headers: _headers,
    );
    final body = _decode(res);
    if (res.statusCode >= 400) {
      throw ApiException(_errorMessage(body, res.statusCode));
    }
    return body;
  }

  Future<Map<String, dynamic>> createLead({
    required String title,
    String? notes,
  }) async {
    final res = await http.post(
      _uri('/api/v1/leads'),
      headers: _headers,
      body: jsonEncode({
        'title': title,
        'status': 'new',
        if (notes != null && notes.isNotEmpty) 'notes': notes,
      }),
    );
    final body = _decode(res);
    if (res.statusCode >= 400) {
      throw ApiException(_errorMessage(body, res.statusCode));
    }
    return body;
  }

  Future<List<Map<String, dynamic>>> listLeads() async {
    final res = await http.get(
      _uri('/api/v1/leads', {'page_size': '25'}),
      headers: _headers,
    );
    final body = _decode(res);
    if (res.statusCode >= 400) {
      throw ApiException(_errorMessage(body, res.statusCode));
    }
    return (body['items'] as List<dynamic>? ?? [])
        .cast<Map<String, dynamic>>();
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
      return error['message'] as String;
    }
    return 'Request failed ($status)';
  }
}

class ApiException implements Exception {
  ApiException(this.message);
  final String message;

  @override
  String toString() => message;
}
