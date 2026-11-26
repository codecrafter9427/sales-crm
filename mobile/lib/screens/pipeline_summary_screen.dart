import 'package:flutter/material.dart';

import '../services/api_client.dart';
import '../widgets/stub_banner.dart';

class PipelineSummaryScreen extends StatefulWidget {
  const PipelineSummaryScreen({super.key, required this.api});

  final ApiClient api;

  @override
  State<PipelineSummaryScreen> createState() => _PipelineSummaryScreenState();
}

class _PipelineSummaryScreenState extends State<PipelineSummaryScreen> {
  bool _loading = true;
  String? _error;
  String _openValue = '—';
  List<Map<String, dynamic>> _stages = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      if (widget.api.token == null) {
        await widget.api.demoLogin('demo@salescrm.local', 'demo');
      }
      final pipelines = await widget.api.listPipelines();
      final items = (pipelines['items'] as List<dynamic>? ?? []);
      if (items.isEmpty) {
        setState(() {
          _stages = const [];
          _openValue = '\$0';
          _loading = false;
        });
        return;
      }
      final id = items.first['id'] as String;
      final board = await widget.api.getPipelineBoard(id);
      final stages = (board['stages'] as List<dynamic>? ?? [])
          .cast<Map<String, dynamic>>();
      if (!mounted) return;
      setState(() {
        _stages = stages;
        _openValue =
            '\$${board['open_pipeline_value'] ?? '0'}';
        _loading = false;
      });
    } catch (err) {
      if (!mounted) return;
      setState(() {
        _error = err.toString();
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const StubBanner(
            title: 'Pipeline summary',
            message:
                'Live stage counts from /pipelines/{id}/board. Stage updates '
                'and business-card OCR remain Coming Soon.',
          ),
          const SizedBox(height: 12),
          Text(
            'Open pipeline value',
            style: Theme.of(context).textTheme.titleMedium,
          ),
          Text(
            _openValue,
            style: Theme.of(context).textTheme.headlineMedium,
          ),
          const SizedBox(height: 16),
          if (_loading) const Center(child: CircularProgressIndicator()),
          if (_error != null)
            Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
          if (!_loading && _error == null && _stages.isEmpty)
            const Text('No pipeline stages loaded.'),
          ..._stages.map(
            (stage) => Card(
              child: ListTile(
                title: Text(stage['stage_name']?.toString() ?? 'Stage'),
                trailing: Text('${stage['deal_count'] ?? 0} deals'),
                subtitle: Text('\$${stage['total_amount'] ?? '0'}'),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
