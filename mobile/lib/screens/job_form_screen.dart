import 'package:flutter/material.dart';

import '../services/api_client.dart';

class JobFormScreen extends StatefulWidget {
  const JobFormScreen({super.key});

  @override
  State<JobFormScreen> createState() => _JobFormScreenState();
}

class _JobFormScreenState extends State<JobFormScreen> {
  final _formKey = GlobalKey<FormState>();
  final _title = TextEditingController();
  final _category = TextEditingController();
  final _salary = TextEditingController();
  final _location = TextEditingController();
  final _schedule = TextEditingController();
  final _requirements = TextEditingController();
  String _jobType = 'full_time';
  bool _saving = false;

  @override
  void dispose() {
    _title.dispose();
    _category.dispose();
    _salary.dispose();
    _location.dispose();
    _schedule.dispose();
    _requirements.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Ажлын зар оруулах', style: TextStyle(fontWeight: FontWeight.w800)),
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 8, 20, 28),
          children: [
            const _ApprovalNotice(),
            const SizedBox(height: 18),
            Text(
              'Ажлын төрөл',
              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w800,
                  ),
            ),
            const SizedBox(height: 10),
            SegmentedButton<String>(
              segments: const [
                ButtonSegment(
                  value: 'full_time',
                  icon: Icon(Icons.business_center_outlined),
                  label: Text('Байнгын'),
                ),
                ButtonSegment(
                  value: 'part_time',
                  icon: Icon(Icons.schedule_outlined),
                  label: Text('Цагийн'),
                ),
              ],
              selected: {_jobType},
              onSelectionChanged: (value) => setState(() => _jobType = value.first),
            ),
            const SizedBox(height: 18),
            _JobField(
              controller: _title,
              label: 'Ажлын байрны нэр',
              icon: Icons.badge_outlined,
            ),
            _JobField(
              controller: _category,
              label: 'Ангилал',
              icon: Icons.category_outlined,
            ),
            _JobField(
              controller: _salary,
              label: 'Цалин',
              icon: Icons.payments_outlined,
              keyboardType: TextInputType.number,
            ),
            _JobField(
              controller: _location,
              label: 'Байршил',
              icon: Icons.location_on_outlined,
            ),
            _JobField(
              controller: _schedule,
              label: 'Ажлын цагийн хуваарь',
              icon: Icons.schedule_outlined,
            ),
            _JobField(
              controller: _requirements,
              label: 'Тавигдах шаардлага',
              icon: Icons.fact_check_outlined,
              maxLines: 5,
              maxLength: 1000,
            ),
            const SizedBox(height: 4),
            OutlinedButton.icon(
              onPressed: _preview,
              style: OutlinedButton.styleFrom(
                minimumSize: const Size.fromHeight(54),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
              ),
              icon: const Icon(Icons.visibility_outlined),
              label: const Text('Зараа урьдчилан харах'),
            ),
            const SizedBox(height: 12),
            FilledButton.icon(
              onPressed: _saving ? null : _submit,
              style: FilledButton.styleFrom(
                minimumSize: const Size.fromHeight(56),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
              ),
              icon: const Icon(Icons.publish_outlined),
              label: Text(_saving ? 'Илгээж байна...' : 'Админд илгээх'),
            ),
          ],
        ),
      ),
    );
  }

  void _preview() {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (context) => _JobPreview(
        title: _title.text.trim(),
        category: _category.text.trim(),
        salary: _salary.text.trim(),
        location: _location.text.trim(),
        schedule: _schedule.text.trim(),
        requirements: _requirements.text.trim(),
        jobType: _jobType,
      ),
    );
  }

  Future<void> _submit() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    setState(() => _saving = true);
    try {
      await ApiClient().createJob({
        'title': _title.text.trim(),
        'category': _category.text.trim(),
        'salary': _salary.text.trim(),
        'location': _location.text.trim(),
        'schedule': _schedule.text.trim(),
        'job_type': _jobType,
        'requirements': _requirements.text.trim(),
      });
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Зар админд илгээгдлээ.')),
      );
      Navigator.of(context).pop();
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.toString())));
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }
}

class _ApprovalNotice extends StatelessWidget {
  const _ApprovalNotice();

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            const Icon(Icons.shield_outlined, color: Color(0xFF5B3FD6), size: 30),
            const SizedBox(width: 12),
            const Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Админ батална', style: TextStyle(fontWeight: FontWeight.w800)),
                  SizedBox(height: 3),
                  Text('Зар шалгагдсаны дараа нийтлэгдэнэ.'),
                ],
              ),
            ),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
              decoration: BoxDecoration(
                color: const Color(0xFFFFF4D8),
                borderRadius: BorderRadius.circular(99),
              ),
              child: const Text(
                'Шалгана',
                style: TextStyle(color: Color(0xFFD97706), fontSize: 12),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _JobField extends StatelessWidget {
  const _JobField({
    required this.controller,
    required this.label,
    required this.icon,
    this.keyboardType,
    this.maxLines = 1,
    this.maxLength,
  });

  final TextEditingController controller;
  final String label;
  final IconData icon;
  final TextInputType? keyboardType;
  final int maxLines;
  final int? maxLength;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: TextFormField(
        controller: controller,
        keyboardType: keyboardType,
        maxLines: maxLines,
        maxLength: maxLength,
        decoration: InputDecoration(
          labelText: label,
          prefixIcon: Icon(icon, color: const Color(0xFF5B3FD6)),
          suffixText: '*',
          suffixStyle: const TextStyle(color: Color(0xFFDC2626)),
          filled: true,
          fillColor: Colors.white,
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(16)),
          enabledBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(16),
            borderSide: const BorderSide(color: Color(0xFFE4E2EC)),
          ),
        ),
        validator: (value) => (value?.trim().isEmpty ?? true) ? '$label оруулна уу.' : null,
      ),
    );
  }
}

class _JobPreview extends StatelessWidget {
  const _JobPreview({
    required this.title,
    required this.category,
    required this.salary,
    required this.location,
    required this.schedule,
    required this.requirements,
    required this.jobType,
  });

  final String title;
  final String category;
  final String salary;
  final String location;
  final String schedule;
  final String requirements;
  final String jobType;

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      child: Padding(
        padding: EdgeInsets.fromLTRB(20, 4, 20, 20 + MediaQuery.viewInsetsOf(context).bottom),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Зарын урьдчилсан харагдац', style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 16),
            Text(title, style: Theme.of(context).textTheme.headlineSmall),
            const SizedBox(height: 7),
            Text(
              salary,
              style: const TextStyle(
                color: Color(0xFF5B3FD6),
                fontSize: 22,
                fontWeight: FontWeight.w800,
              ),
            ),
            const SizedBox(height: 12),
            Text('${jobType == 'part_time' ? 'Цагийн ажил' : 'Байнгын ажил'} • $category'),
            const SizedBox(height: 7),
            Text('$location • $schedule'),
            const Divider(height: 28),
            const Text('Тавигдах шаардлага', style: TextStyle(fontWeight: FontWeight.w800)),
            const SizedBox(height: 7),
            Text(requirements),
          ],
        ),
      ),
    );
  }
}
