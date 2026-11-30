import 'package:flutter/material.dart';

import '../services/api_client.dart';
import '../theme/app_theme.dart';
import 'leads_screen.dart';
import 'pipeline_summary_screen.dart';
import 'today_tasks_screen.dart';

class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  final ApiClient _api = ApiClient();
  int _index = 0;
  String _status = 'Connecting…';

  @override
  void initState() {
    super.initState();
    _bootstrap();
  }

  Future<void> _bootstrap() async {
    try {
      await _api.demoLogin('demo@salescrm.local', 'demo');
      if (!mounted) return;
      setState(() => _status = 'demo@salescrm.local');
    } on ApiException catch (err) {
      if (!mounted) return;
      final label = err.isNetwork
          ? 'Network error'
          : err.isSessionExpired || err.isUnauthorized
              ? 'Session / auth error'
              : 'API error';
      setState(() => _status = '$label — ${err.message}');
    } catch (err) {
      if (!mounted) return;
      setState(() => _status = 'API offline — ${err.toString()}');
    }
  }

  @override
  Widget build(BuildContext context) {
    final pages = [
      TodayTasksScreen(api: _api),
      PipelineSummaryScreen(api: _api),
      LeadsScreen(api: _api),
    ];

    return Scaffold(
      appBar: AppBar(
        title: const Text('Sales CRM'),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 180),
                child: Text(
                  _status,
                  overflow: TextOverflow.ellipsis,
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: AppColors.muted,
                        fontWeight: FontWeight.w600,
                      ),
                ),
              ),
            ),
          ),
        ],
      ),
      body: pages[_index],
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (value) => setState(() => _index = value),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.today_outlined),
            selectedIcon: Icon(Icons.today),
            label: 'Today',
          ),
          NavigationDestination(
            icon: Icon(Icons.view_kanban_outlined),
            selectedIcon: Icon(Icons.view_kanban),
            label: 'Pipeline',
          ),
          NavigationDestination(
            icon: Icon(Icons.person_search_outlined),
            selectedIcon: Icon(Icons.person_search),
            label: 'Leads',
          ),
        ],
      ),
    );
  }
}
