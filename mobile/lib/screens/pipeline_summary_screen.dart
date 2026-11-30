import 'package:flutter/material.dart';

import '../services/api_client.dart';
import '../theme/app_theme.dart';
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

  Widget _totalChip(String label, String value) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
      decoration: BoxDecoration(
        color: AppColors.surfaceMuted,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: const TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.w700,
              color: AppColors.muted,
              letterSpacing: 0.4,
            ),
          ),
          const SizedBox(height: 2),
          Text(
            value,
            style: const TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w800,
              color: AppColors.ink,
            ),
          ),
        ],
      ),
    );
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
          const SizedBox(height: 14),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              _totalChip('Open', _openValue),
              _totalChip('Won', _wonTotal),
              _totalChip('Lost', _lostTotal),
            ],
          ),
          const SizedBox(height: 16),
          if (_loading) const Center(child: CircularProgressIndicator()),
          if (_error != null)
            Text(
              _error!,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          if (!_loading && _error == null && _stages.isEmpty)
            Text(
              'No pipeline stages loaded.',
              style: Theme.of(context).textTheme.bodyMedium,
            ),
          ..._stages.expand((stage) {
            final deals = (stage['deals'] as List<dynamic>? ?? [])
                .cast<Map<String, dynamic>>();
            final isWon = stage['is_won'] == true;
            final isLost = stage['is_lost'] == true;
            final rail = isLost
                ? AppColors.danger
                : isWon
                    ? AppColors.accent
                    : AppColors.accent;
            return [
              Container(
                margin: const EdgeInsets.only(bottom: 8, top: 4),
                padding: const EdgeInsets.fromLTRB(12, 10, 12, 10),
                decoration: BoxDecoration(
                  color: AppColors.surface,
                  borderRadius: BorderRadius.circular(10),
                  border: Border(
                    left: BorderSide(color: rail, width: 3),
                    top: const BorderSide(color: AppColors.border),
                    right: const BorderSide(color: AppColors.border),
                    bottom: const BorderSide(color: AppColors.border),
                  ),
                ),
                child: Row(
                  children: [
                    Expanded(
                      child: Text(
                        stage['stage_name']?.toString() ?? 'Stage',
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                    ),
                    Text(
                      '${stage['deal_count'] ?? 0} · \$${stage['total_amount'] ?? '0'}',
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                    ),
                  ],
                ),
              ),
              ...deals.map(
                (deal) => Padding(
                  padding: const EdgeInsets.only(left: 4, bottom: 8),
                  child: Card(
                    child: ListTile(
                      title: Text(
                        deal['name']?.toString() ?? 'Deal',
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      subtitle: Text(
                        '${deal['currency'] ?? 'USD'} ${deal['amount'] ?? '0'}',
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                      trailing: const Icon(
                        Icons.chevron_right,
                        color: AppColors.muted,
                      ),
                      onTap: () => _openDeal(deal),
                    ),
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
