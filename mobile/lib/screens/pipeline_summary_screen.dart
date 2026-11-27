import 'package:flutter/material.dart';

import '../services/api_client.dart';
import 'deal_detail_screen.dart';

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
  String _wonTotal = '—';
  String _lostTotal = '—';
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
          _wonTotal = '\$0';
          _lostTotal = '\$0';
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
        _openValue = '\$${board['open_pipeline_value'] ?? '0'}';
        _wonTotal = '\$${board['won_total'] ?? '0'}';
        _lostTotal = '\$${board['lost_total'] ?? '0'}';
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

  Future<void> _openDeal(Map<String, dynamic> deal) async {
    await Navigator.of(context).push<bool>(
      MaterialPageRoute(
        builder: (_) => DealDetailScreen(
          api: widget.api,
          deal: deal,
          stages: _stages,
        ),
      ),
    );
    if (!mounted) return;
    await _load();
  }

  @override
  Widget build(BuildContext context) {
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(
            'Pipeline',
            style: Theme.of(context).textTheme.titleLarge,
          ),
          const SizedBox(height: 4),
          Text(
            'Tap a deal to update stage, log activity, or create a follow-up. '
            'Won/Lost requires confirmation.',
            style: Theme.of(context).textTheme.bodyMedium,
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
          const SizedBox(height: 4),
          Text('Won $_wonTotal · Lost $_lostTotal'),
          const SizedBox(height: 16),
          if (_loading) const Center(child: CircularProgressIndicator()),
          if (_error != null)
            Text(
              _error!,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          if (!_loading && _error == null && _stages.isEmpty)
            const Text('No pipeline stages loaded.'),
          ..._stages.expand((stage) {
            final deals = (stage['deals'] as List<dynamic>? ?? [])
                .cast<Map<String, dynamic>>();
            return [
              Card(
                child: ListTile(
                  title: Text(stage['stage_name']?.toString() ?? 'Stage'),
                  trailing: Text('${stage['deal_count'] ?? 0} deals'),
                  subtitle: Text('\$${stage['total_amount'] ?? '0'}'),
                ),
              ),
              ...deals.map(
                (deal) => Padding(
                  padding: const EdgeInsets.only(left: 8, bottom: 4),
                  child: ListTile(
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(8),
                      side: BorderSide(
                        color: Theme.of(context).colorScheme.outlineVariant,
                      ),
                    ),
                    title: Text(deal['name']?.toString() ?? 'Deal'),
                    subtitle: Text(
                      '${deal['currency'] ?? 'USD'} ${deal['amount'] ?? '0'}',
                    ),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => _openDeal(deal),
                  ),
                ),
              ),
            ];
          }),
        ],
      ),
    );
  }
}
