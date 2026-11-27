import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:sales_crm_mobile/screens/deal_detail_screen.dart';
import 'package:sales_crm_mobile/services/api_client.dart';

class FakeApiClient extends ApiClient {
  FakeApiClient() : super(baseUrl: 'http://test.local');

  final List<Map<String, dynamic>> stageCalls = [];
  final List<Map<String, dynamic>> activityCalls = [];
  final List<Map<String, dynamic>> taskCalls = [];

  List<Map<String, dynamic>> activities = [
    {
      'id': 'a1',
      'subject': 'Seeded note',
      'activity_type': 'note',
      'occurred_at': '2026-01-01T12:00:00Z',
    },
  ];

  @override
  Future<List<Map<String, dynamic>>> listActivities({
    String? dealId,
    bool chronological = true,
  }) async {
    return List<Map<String, dynamic>>.from(activities);
  }

  @override
  Future<Map<String, dynamic>> updateDealStage({
    required String dealId,
    required String stageId,
    bool confirmWonLost = false,
    String? wonReason,
    String? lostReason,
  }) async {
    stageCalls.add({
      'dealId': dealId,
      'stageId': stageId,
      'confirmWonLost': confirmWonLost,
      'wonReason': wonReason,
      'lostReason': lostReason,
    });
    if ((stageId == 'won' || stageId == 'lost') && !confirmWonLost) {
      throw ApiException('Moving to Won or Lost requires confirm_won_lost=true');
    }
    return {
      'id': dealId,
      'name': 'Acme Roof',
      'amount': '12000',
      'currency': 'USD',
      'probability': stageId == 'won' ? 100 : 40,
      'stage_id': stageId,
    };
  }

  @override
  Future<Map<String, dynamic>> createActivity({
    required String activityType,
    required String subject,
    String? body,
    String? dealId,
    String? leadId,
    String? contactId,
  }) async {
    final row = {
      'id': 'a-new',
      'activity_type': activityType,
      'subject': subject,
      'body': body,
      'deal_id': dealId,
      'occurred_at': '2026-11-27T00:00:00Z',
    };
    activityCalls.add(row);
    activities = [...activities, row];
    return row;
  }

  @override
  Future<Map<String, dynamic>> createTask({
    required String title,
    String? description,
    String? dueAt,
    String priority = 'medium',
    String? dealId,
    String? leadId,
    String? contactId,
  }) async {
    final row = {
      'id': 't-new',
      'title': title,
      'priority': priority,
      'due_at': dueAt,
      'deal_id': dealId,
      'status': 'open',
    };
    taskCalls.add(row);
    return row;
  }
}

void main() {
  final stages = [
    {
      'stage_id': 'qualified',
      'stage_name': 'Qualified',
      'is_won': false,
      'is_lost': false,
    },
    {
      'stage_id': 'proposal',
      'stage_name': 'Proposal',
      'is_won': false,
      'is_lost': false,
    },
    {
      'stage_id': 'won',
      'stage_name': 'Won',
      'is_won': true,
      'is_lost': false,
    },
    {
      'stage_id': 'lost',
      'stage_name': 'Lost',
      'is_won': false,
      'is_lost': true,
    },
  ];

  final deal = {
    'id': 'deal-1',
    'name': 'Acme Roof',
    'amount': '12000',
    'currency': 'USD',
    'probability': 40,
    'stage_id': 'qualified',
  };

  Future<void> pumpDeal(WidgetTester tester, FakeApiClient api) async {
    await tester.pumpWidget(
      MaterialApp(
        home: DealDetailScreen(api: api, deal: deal, stages: stages),
      ),
    );
    // Avoid pumpAndSettle — CircularProgressIndicator never idles.
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 50));
  }

  testWidgets('logs activity and creates follow-up task', (tester) async {
    final api = FakeApiClient();
    await pumpDeal(tester, api);

    expect(find.text('Seeded note'), findsOneWidget);

    await tester.enterText(
      find.byKey(const Key('activity_subject')),
      'Called decision maker',
    );
    await tester.tap(find.byKey(const Key('log_activity')));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 50));

    expect(api.activityCalls, hasLength(1));
    expect(api.activityCalls.first['subject'], 'Called decision maker');
    expect(api.activityCalls.first['deal_id'], 'deal-1');
    expect(find.text('Activity recorded.'), findsOneWidget);
    expect(find.text('Called decision maker'), findsOneWidget);

    await tester.ensureVisible(find.byKey(const Key('task_title')));
    await tester.pump();
    await tester.enterText(
      find.byKey(const Key('task_title')),
      'Send proposal',
    );
    await tester.ensureVisible(find.byKey(const Key('create_follow_up')));
    await tester.pump();
    await tester.tap(find.byKey(const Key('create_follow_up')));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 50));

    expect(api.taskCalls, hasLength(1));
    expect(api.taskCalls.first['title'], 'Send proposal');
    expect(api.taskCalls.first['deal_id'], 'deal-1');
    expect(find.textContaining('Today tab'), findsOneWidget);
  });

  testWidgets('mid-stage change patches without confirm', (tester) async {
    final api = FakeApiClient();
    await pumpDeal(tester, api);

    await tester.tap(find.byKey(const Key('stage_picker')));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 50));
    await tester.tap(find.text('Proposal').last);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 50));

    expect(api.stageCalls, hasLength(1));
    expect(api.stageCalls.first['stageId'], 'proposal');
    expect(api.stageCalls.first['confirmWonLost'], false);
    expect(find.text('Stage updated.'), findsOneWidget);
  });

  testWidgets('Won requires confirmation dialog', (tester) async {
    final api = FakeApiClient();
    await pumpDeal(tester, api);

    await tester.tap(find.byKey(const Key('stage_picker')));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 50));
    await tester.tap(find.text('Won').last);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 50));

    expect(find.text('Confirm Won'), findsOneWidget);
    expect(api.stageCalls, isEmpty);

    await tester.tap(find.text('Confirm'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 50));

    expect(api.stageCalls, hasLength(1));
    expect(api.stageCalls.first['stageId'], 'won');
    expect(api.stageCalls.first['confirmWonLost'], true);
  });
}
