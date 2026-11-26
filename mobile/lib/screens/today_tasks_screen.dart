import 'package:flutter/material.dart';

import '../widgets/stub_banner.dart';

class TodayTasksScreen extends StatelessWidget {
  const TodayTasksScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const StubBanner(
          title: "Today's tasks",
          message:
              'Task list, overdue reminders, and sync are Coming Soon. '
              'Items below are static stubs.',
        ),
        const SizedBox(height: 12),
        _stubTile(
          context,
          title: 'Call Acme decision maker',
          subtitle: 'Overdue · high priority (stub)',
          icon: Icons.phone_missed_outlined,
        ),
        _stubTile(
          context,
          title: 'Send proposal to Northwind',
          subtitle: 'Due today · medium (stub)',
          icon: Icons.mail_outline,
        ),
        _stubTile(
          context,
          title: 'Log meeting notes — Contoso',
          subtitle: 'Due today · low (stub)',
          icon: Icons.note_alt_outlined,
        ),
        const SizedBox(height: 8),
        FilledButton.tonal(
          onPressed: null,
          child: const Text('Add task (Coming Soon)'),
        ),
      ],
    );
  }

  Widget _stubTile(
    BuildContext context, {
    required String title,
    required String subtitle,
    required IconData icon,
  }) {
    return Card(
      margin: const EdgeInsets.only(bottom: 8),
      child: ListTile(
        leading: Icon(icon),
        title: Text(title),
        subtitle: Text(subtitle),
        trailing: Checkbox(value: false, onChanged: null),
        enabled: false,
      ),
    );
  }
}
