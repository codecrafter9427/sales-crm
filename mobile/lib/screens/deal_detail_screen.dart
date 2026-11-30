import 'package:flutter/material.dart';

import '../services/api_client.dart';
import '../theme/app_theme.dart';

/// Deal workflow: change stage, log activity, create follow-up task.
class DealDetailScreen extends StatefulWidget {
  const DealDetailScreen({
    super.key,
    required this.api,
    required this.deal,
    required this.stages,
  });

  final ApiClient api;
  final Map<String, dynamic> deal;

  /// Board stage rows: stage_id, stage_name, is_won, is_lost.
  final List<Map<String, dynamic>> stages;

  @override
  State<DealDetailScreen> createState() => DealDetailScreenState();
}

class DealDetailScreenState extends State<DealDetailScreen> {
  static const activityTypes = ['note', 'call', 'meeting', 'email'];
  static const priorities = ['low', 'medium', 'high'];

  late Map<String, dynamic> _deal;
  late String _stageId;
  bool _busy = false;
  bool _changed = false;
  String? _error;
  String? _notice;

  List<Map<String, dynamic>> _activities = const [];
  bool _loadingActivities = true;

  final _activitySubject = TextEditingController();
  final _activityBody = TextEditingController();
  String _activityType = 'note';

  final _taskTitle = TextEditingController();
  String _taskPriority = 'medium';
  DateTime _taskDue = DateTime.now().toUtc().add(const Duration(days: 1));

  @override
  void initState() {
    super.initState();
    _deal = Map<String, dynamic>.from(widget.deal);
    _stageId = _deal['stage_id']?.toString() ?? '';
    _loadActivities();
  }

  @override
  void dispose() {
    _activitySubject.dispose();
    _activityBody.dispose();
    _taskTitle.dispose();
    super.dispose();
  }

  Future<void> _loadActivities() async {
    setState(() {
      _loadingActivities = true;
      _error = null;
    });
    try {
      final items = await widget.api.listActivities(
        dealId: _deal['id']?.toString(),
        chronological: true,
      );
      if (!mounted) return;
      setState(() {
        _activities = items;
        _loadingActivities = false;
      });
    } catch (err) {
      if (!mounted) return;
      setState(() {
        _error = err.toString();
        _loadingActivities = false;
      });
    }
  }

  Map<String, dynamic>? _stageById(String id) {
    for (final s in widget.stages) {
      if (s['stage_id']?.toString() == id) return s;
    }
    return null;
  }

  Future<void> _onStageSelected(String? nextId) async {
    if (nextId == null || nextId == _stageId || _busy) return;
    final stage = _stageById(nextId);
    if (stage == null) return;

    final isWon = stage['is_won'] == true;
    final isLost = stage['is_lost'] == true;
    if (isWon || isLost) {
      final confirmed = await _confirmWonLost(
        stageName: stage['stage_name']?.toString() ?? 'stage',
        isWon: isWon,
      );
      if (confirmed == null) return;
      await _applyStage(
        nextId,
        confirmWonLost: true,
        wonReason: isWon ? confirmed : null,
        lostReason: isLost ? confirmed : null,
      );
      return;
    }

    await _applyStage(nextId);
  }

  /// Returns optional reason string, or null if cancelled.
  Future<String?> _confirmWonLost({
    required String stageName,
    required bool isWon,
  }) async {
    final reasonCtrl = TextEditingController();
    final result = await showDialog<String>(
      context: context,
      builder: (ctx) {
        return AlertDialog(
          title: Text('Confirm $stageName'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                isWon
                    ? 'Mark this deal as Won? Pipeline totals will update.'
                    : 'Mark this deal as Lost? Pipeline totals will update.',
              ),
              const SizedBox(height: 12),
              TextField(
                controller: reasonCtrl,
                decoration: InputDecoration(
                  labelText: isWon ? 'Won reason (optional)' : 'Lost reason (optional)',
                  border: const OutlineInputBorder(),
                ),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(ctx, reasonCtrl.text.trim()),
              child: const Text('Confirm'),
            ),
          ],
        );
      },
    );
    reasonCtrl.dispose();
    return result;
  }

  Future<void> _applyStage(
    String stageId, {
    bool confirmWonLost = false,
    String? wonReason,
    String? lostReason,
  }) async {
    setState(() {
      _busy = true;
      _error = null;
      _notice = null;
    });
    try {
      final updated = await widget.api.updateDealStage(
        dealId: _deal['id'].toString(),
        stageId: stageId,
        confirmWonLost: confirmWonLost,
        wonReason: wonReason,
        lostReason: lostReason,
      );
      if (!mounted) return;
      setState(() {
        _deal = updated;
        _stageId = updated['stage_id']?.toString() ?? stageId;
        _changed = true;
        _notice = 'Stage updated.';
        _busy = false;
      });
    } catch (err) {
      if (!mounted) return;
      setState(() {
        _error = err.toString();
        _busy = false;
      });
    }
  }

  Future<void> _submitActivity() async {
    final subject = _activitySubject.text.trim();
    if (subject.isEmpty || _busy) return;
    setState(() {
      _busy = true;
      _error = null;
      _notice = null;
    });
    try {
      await widget.api.createActivity(
        activityType: _activityType,
        subject: subject,
        body: _activityBody.text.trim(),
        dealId: _deal['id']?.toString(),
      );
      _activitySubject.clear();
      _activityBody.clear();
      if (!mounted) return;
      setState(() {
        _changed = true;
        _notice = 'Activity recorded.';
        _busy = false;
      });
      await _loadActivities();
    } catch (err) {
      if (!mounted) return;
      setState(() {
        _error = err.toString();
        _busy = false;
      });
    }
  }

  Future<void> _submitTask() async {
    final title = _taskTitle.text.trim();
    if (title.isEmpty || _busy) return;
    setState(() {
      _busy = true;
      _error = null;
      _notice = null;
    });
    try {
      await widget.api.createTask(
        title: title,
        priority: _taskPriority,
        dueAt: _taskDue.toUtc().toIso8601String(),
        dealId: _deal['id']?.toString(),
      );
      _taskTitle.clear();
      if (!mounted) return;
      setState(() {
        _changed = true;
        _notice = 'Follow-up task created — check the Today tab.';
        _busy = false;
      });
    } catch (err) {
      if (!mounted) return;
      setState(() {
        _error = err.toString();
        _busy = false;
      });
    }
  }

  Future<void> _pickDueDate() async {
    final local = _taskDue.toLocal();
    final picked = await showDatePicker(
      context: context,
      initialDate: local,
      firstDate: DateTime.now().subtract(const Duration(days: 1)),
      lastDate: DateTime.now().add(const Duration(days: 365)),
    );
    if (picked == null) return;
    setState(() {
      _taskDue = DateTime.utc(
        picked.year,
        picked.month,
        picked.day,
        17,
      );
    });
  }

  @override
  Widget build(BuildContext context) {
    final amount = _deal['amount']?.toString() ?? '0';
    final currency = _deal['currency']?.toString() ?? 'USD';
    final name = _deal['name']?.toString() ?? 'Deal';

    return Scaffold(
      appBar: AppBar(
        title: Text(name),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back),
          onPressed: () => Navigator.pop(context, _changed),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppColors.border),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    '$currency $amount',
                    style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                          fontWeight: FontWeight.w800,
                          color: AppColors.ink,
                        ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    'Probability ${_deal['probability'] ?? '—'}%',
                    style: Theme.of(context).textTheme.bodyMedium,
                  ),
                ],
              ),
            ),
            if (_notice != null) ...[
              const SizedBox(height: 8),
              Text(
                _notice!,
                style: const TextStyle(
                  color: AppColors.accentInk,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ],
            if (_error != null) ...[
              const SizedBox(height: 8),
              Text(
                _error!,
                style: TextStyle(color: Theme.of(context).colorScheme.error),
              ),
            ],
            const SizedBox(height: 16),
            Text('Stage', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            DropdownButtonFormField<String>(
              key: const Key('stage_picker'),
              value: widget.stages.any((s) => s['stage_id']?.toString() == _stageId)
                  ? _stageId
                  : null,
              decoration: const InputDecoration(
                labelText: 'Pipeline stage',
              ),
              items: widget.stages
                  .map(
                    (s) => DropdownMenuItem(
                      value: s['stage_id']?.toString(),
                      child: Text(s['stage_name']?.toString() ?? 'Stage'),
                    ),
                  )
                  .toList(),
              onChanged: _busy ? null : _onStageSelected,
            ),
            const SizedBox(height: 20),
            Text(
              'Record activity',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            DropdownButtonFormField<String>(
              value: _activityType,
              decoration: const InputDecoration(
                labelText: 'Type',
              ),
              items: activityTypes
                  .map((t) => DropdownMenuItem(value: t, child: Text(t)))
                  .toList(),
              onChanged: _busy
                  ? null
                  : (v) {
                      if (v != null) setState(() => _activityType = v);
                    },
            ),
            const SizedBox(height: 8),
            TextField(
              key: const Key('activity_subject'),
              controller: _activitySubject,
              decoration: const InputDecoration(
                labelText: 'Subject',
              ),
            ),
            const SizedBox(height: 8),
            TextField(
              key: const Key('activity_body'),
              controller: _activityBody,
              maxLines: 3,
              decoration: const InputDecoration(
                labelText: 'Notes (optional)',
              ),
            ),
            const SizedBox(height: 8),
            FilledButton(
              key: const Key('log_activity'),
              onPressed: _busy ? null : _submitActivity,
              child: Text(_busy ? 'Saving…' : 'Log activity'),
            ),
            const SizedBox(height: 20),
            Text(
              'Follow-up task',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            TextField(
              key: const Key('task_title'),
              controller: _taskTitle,
              decoration: const InputDecoration(
                labelText: 'Task title',
              ),
            ),
            const SizedBox(height: 8),
            DropdownButtonFormField<String>(
              value: _taskPriority,
              decoration: const InputDecoration(
                labelText: 'Priority',
              ),
              items: priorities
                  .map((p) => DropdownMenuItem(value: p, child: Text(p)))
                  .toList(),
              onChanged: _busy
                  ? null
                  : (v) {
                      if (v != null) setState(() => _taskPriority = v);
                    },
            ),
            const SizedBox(height: 8),
            ListTile(
              contentPadding: EdgeInsets.zero,
              title: const Text('Due date (UTC)'),
              subtitle: Text(_taskDue.toUtc().toIso8601String().split('T').first),
              trailing: IconButton(
                icon: const Icon(Icons.calendar_today),
                onPressed: _busy ? null : _pickDueDate,
              ),
            ),
            FilledButton.tonal(
              key: const Key('create_follow_up'),
              onPressed: _busy ? null : _submitTask,
              child: const Text('Create follow-up'),
            ),
            const SizedBox(height: 20),
            Text(
              'Activity timeline',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            if (_loadingActivities)
              const Center(child: CircularProgressIndicator()),
            if (!_loadingActivities && _activities.isEmpty)
              Text(
                'No activities yet.',
                style: Theme.of(context).textTheme.bodyMedium,
              ),
            ..._activities.map(
              (a) => Container(
                margin: const EdgeInsets.only(bottom: 8),
                padding: const EdgeInsets.fromLTRB(12, 10, 12, 10),
                decoration: const BoxDecoration(
                  border: Border(
                    left: BorderSide(color: AppColors.accent, width: 3),
                  ),
                  color: AppColors.surfaceMuted,
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      (a['activity_type']?.toString() ?? 'note').toUpperCase(),
                      style: const TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 0.6,
                        color: AppColors.accent,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      a['subject']?.toString() ?? 'Activity',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    if (a['occurred_at'] != null)
                      Text(
                        a['occurred_at'].toString(),
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
