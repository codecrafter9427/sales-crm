import 'package:flutter/material.dart';

import 'screens/home_shell.dart';
import 'theme/app_theme.dart';

void main() {
  runApp(const SalesCrmApp());
}

class SalesCrmApp extends StatelessWidget {
  const SalesCrmApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Sales CRM',
      debugShowCheckedModeBanner: false,
      theme: buildSalesCrmTheme(),
      home: const HomeShell(),
    );
  }
}
