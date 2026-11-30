import 'package:flutter/material.dart';

import '../services/api_client.dart';
import '../theme/app_theme.dart';
import '../widgets/stub_banner.dart';

class TodayTasksScreen extends StatefulWidget {
  const TodayTasksScreen({super.key, required this.api});

  final ApiClient api;

  @override
  State<TodayTasksScreen> createState() => _TodayTasksScreenState();
}

class _TodayTasksScreenState extends State<TodayTasksScreen> {
  bool _loading = true;
  String? _error;
  List<Map<String, dynamic>> _tasks = const [];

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
      final tasks = await widget.api.listTasks(status: 'open');
      if (!mounted) return;
      setState(() {
        _tasks = tasks;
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
            title: "Today's tasks",
            message:
                'Open follow-ups from the API, including tasks created on a '
                'deal. Offline drafts and in-app reminders remain Coming Soon.',
          ),
          const SizedBox(height: 16),
          if (_loading) const Center(child: CircularProgressIndicator()),
          if (_error != null)
            Text(
              _error!,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          if (!_loading && _error == null && _tasks.isEmpty)
            Text(
              'No open tasks.',
              style: Theme.of(context).textTheme.bodyMedium,
            ),
          ..._tasks.map((task) {
            final due = task['due_at'];
            final overdue = due is String &&
                DateTime.tryParse(due)?.isBefore(DateTime.now()) == true;
            final priority = task['priority']?.toString() ?? 'medium';
            return Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: Card(
                child: ListTile(
                  contentPadding: const EdgeInsets.symmetric(
                    horizontal: 14,
                    vertical: 6,
                  ),
                  leading: CircleAvatar(
                    backgroundColor: overdue
                        ? AppColors.warn.withValues(alpha: 0.15)
                        : AppColors.accent.withValues(alpha: 0.12),
                    foregroundColor:
                        overdue ? AppColors.warn : AppColors.accent,
                    child: Icon(
                      overdue
                          ? Icons.warning_amber_outlined
                          : Icons.task_alt,
                      size: 20,
                    ),
                  ),
                  title: Text(
                    task['title']?.toString() ?? 'Task',
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                  subtitle: Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: Wrap(
                      spacing: 6,
                      runSpacing: 4,
                      children: [
                        Chip(
                          label: Text(priority),
                          visualDensity: VisualDensity.compact,
                          materialTapTargetSize:
                              MaterialTapTargetSize.shrinkWrap,
                        ),
                        if (due != null)
                          Text(
                            'due $due',
                            style: Theme.of(context).textTheme.bodyMedium,
                          ),
                        if (overdue)
                          Text(
                            'overdue',
                            style: Theme.of(context)
                                .textTheme
                                .bodyMedium
                                ?.copyWith(
                                  color: AppColors.warn,
                                  fontWeight: FontWeight.w700,
                                ),
                          ),
                      ],
                    ),
                  ),
                ),
              ),
            );
          }),
        ],
      ),
    );
  }
}
