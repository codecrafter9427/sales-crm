import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:sales_crm_mobile/main.dart';

void main() {
  testWidgets('Sales CRM app loads home shell', (WidgetTester tester) async {
    await tester.pumpWidget(const SalesCrmApp());
    // Do not pumpAndSettle — demo login + progress indicators keep animating.
    await tester.pump();

    expect(find.text('Sales CRM'), findsOneWidget);
    expect(find.byType(NavigationBar), findsOneWidget);
    expect(find.text('Today'), findsWidgets);
    expect(find.text('Pipeline'), findsWidgets);
    expect(find.text('Leads'), findsWidgets);
  });
}
