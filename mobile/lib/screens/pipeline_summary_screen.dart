import 'package:flutter/material.dart';

import '../widgets/stub_banner.dart';

class PipelineSummaryScreen extends StatelessWidget {
  const PipelineSummaryScreen({super.key});

  static const _stages = [
    ('New', 3),
    ('Qualified', 2),
    ('Proposal', 4),
    ('Negotiation', 2),
    ('Won', 1),
    ('Lost', 0),
  ];

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const StubBanner(
          title: 'Pipeline summary',
          message:
              'Stage counts are fictional stubs. Live deals, stage updates, '
              'and OCR capture are Coming Soon.',
        ),
        const SizedBox(height: 12),
        Text(
          'Open pipeline value',
          style: Theme.of(context).textTheme.titleMedium,
        ),
        Text(
          '\$ —',
          style: Theme.of(context).textTheme.headlineMedium,
        ),
        const SizedBox(height: 16),
        ..._stages.map(
          (stage) => Card(
            child: ListTile(
              title: Text(stage.$1),
              trailing: Text('${stage.$2} deals'),
              enabled: false,
            ),
          ),
        ),
        const SizedBox(height: 8),
        FilledButton(
          onPressed: null,
          child: const Text('Update stage (Coming Soon)'),
        ),
      ],
    );
  }
}
