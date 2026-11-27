import 'package:flutter/material.dart';

import '../services/api_client.dart';
import '../widgets/stub_banner.dart';

class LeadsScreen extends StatefulWidget {
  const LeadsScreen({super.key, required this.api});

  final ApiClient api;

  @override
  State<LeadsScreen> createState() => _LeadsScreenState();
}

class _LeadsScreenState extends State<LeadsScreen> {
  final _titleCtrl = TextEditingController();
  final _notesCtrl = TextEditingController();
  bool _loading = true;
  bool _saving = false;
  String? _error;
  String? _notice;
  List<Map<String, dynamic>> _leads = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _titleCtrl.dispose();
    _notesCtrl.dispose();
    super.dispose();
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
      final leads = await widget.api.listLeads();
      if (!mounted) return;
      setState(() {
        _leads = leads;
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

  Future<void> _create() async {
    final title = _titleCtrl.text.trim();
    if (title.isEmpty) return;
    setState(() {
      _saving = true;
      _error = null;
      _notice = null;
    });
    try {
      await widget.api.createLead(
        title: title,
        notes: _notesCtrl.text.trim(),
      );
      _titleCtrl.clear();
      _notesCtrl.clear();
      setState(() => _notice = 'Lead created — check web Leads list.');
      await _load();
    } catch (err) {
      setState(() => _error = err.toString());
    } finally {
      if (mounted) setState(() => _saving = false);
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
            title: 'Leads',
            message:
                'Create a lead against the shared API so it appears on web. '
                'Business card OCR and contact profile edit remain Coming Soon.',
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _titleCtrl,
            decoration: const InputDecoration(
              labelText: 'Lead title',
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 8),
          TextField(
            controller: _notesCtrl,
            decoration: const InputDecoration(
              labelText: 'Notes',
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 8),
          FilledButton(
            onPressed: _saving ? null : _create,
            child: Text(_saving ? 'Saving…' : 'Create lead'),
          ),
          if (_notice != null) ...[
            const SizedBox(height: 8),
            Text(_notice!, style: TextStyle(color: Theme.of(context).colorScheme.primary)),
          ],
          if (_error != null) ...[
            const SizedBox(height: 8),
            Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
          ],
          const SizedBox(height: 16),
          if (_loading) const Center(child: CircularProgressIndicator()),
          if (!_loading && _leads.isEmpty) const Text('No leads loaded.'),
          ..._leads.map(
            (lead) => Card(
              child: ListTile(
                title: Text(lead['title']?.toString() ?? 'Lead'),
                subtitle: Text(lead['status']?.toString() ?? ''),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
