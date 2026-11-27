import 'package:flutter/material.dart';

import '../services/api_client.dart';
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
                'Live open tasks from the API, including follow-ups created '
                'from a deal. Offline drafts and in-app reminders remain '
                'Coming Soon.',
          ),
          const SizedBox(height: 12),
          if (_loading) const Center(child: CircularProgressIndicator()),
          if (_error != null)
            Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
          if (!_loading && _error == null && _tasks.isEmpty)
            const Text('No open tasks.'),
          ..._tasks.map((task) {
            final due = task['due_at'];
            final overdue = due is String &&
                DateTime.tryParse(due)?.isBefore(DateTime.now()) == true;
            return Card(
              margin: const EdgeInsets.only(bottom: 8),
              child: ListTile(
                leading: Icon(
                  overdue ? Icons.warning_amber_outlined : Icons.task_alt,
                ),
                title: Text(task['title']?.toString() ?? 'Task'),
                subtitle: Text(
                  [
                    task['priority']?.toString() ?? 'medium',
                    if (due != null) 'due $due',
                    if (overdue) 'overdue',
                  ].join(' · '),
                ),
              ),
            );
          }),
        ],
      ),
    );
  }
}
