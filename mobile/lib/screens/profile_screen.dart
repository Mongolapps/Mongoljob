import 'package:flutter/material.dart';

import '../models/user_role.dart';
import '../services/api_client.dart';
import 'job_form_screen.dart';

class ProfileScreen extends StatelessWidget {
  const ProfileScreen({
    required this.role,
    required this.onRoleChanged,
    required this.onLogout,
    super.key,
  });

  final UserRole role;
  final ValueChanged<UserRole> onRoleChanged;
  final VoidCallback onLogout;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Миний хэсэг')),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Text('Та ямар зорилгоор ашиглах вэ?', style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 14),
          SegmentedButton<UserRole>(
            segments: const [
              ButtonSegment(
                value: UserRole.seeker,
                icon: Icon(Icons.person_search_outlined),
                label: Text('Ажил хайгч'),
              ),
              ButtonSegment(
                value: UserRole.employer,
                icon: Icon(Icons.business_outlined),
                label: Text('Ажил олгогч'),
              ),
            ],
            selected: {role},
            onSelectionChanged: (roles) => onRoleChanged(roles.first),
          ),
          const SizedBox(height: 24),
          AnimatedSwitcher(
            duration: const Duration(milliseconds: 220),
            child: role == UserRole.seeker
                ? const SeekerProfileForm(key: ValueKey('seeker'))
                : const BusinessProfileForm(key: ValueKey('employer')),
          ),
          const SizedBox(height: 24),
          TextButton.icon(
            onPressed: onLogout,
            icon: const Icon(Icons.logout),
            label: const Text('Гарах'),
          ),
        ],
      ),
    );
  }
}

class SeekerProfileForm extends StatefulWidget {
  const SeekerProfileForm({super.key});

  @override
  State<SeekerProfileForm> createState() => _SeekerProfileFormState();
}

class _SeekerProfileFormState extends State<SeekerProfileForm> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _phoneController = TextEditingController();
  final _professionController = TextEditingController();
  final _locationController = TextEditingController();
  final _salaryController = TextEditingController();
  final _experienceController = TextEditingController();
  bool _hasPhoto = false;
  bool _saving = false;

  List<TextEditingController> get _controllers => [
        _nameController,
        _phoneController,
        _professionController,
        _locationController,
        _salaryController,
        _experienceController,
      ];

  int get _completion {
    final completed = _controllers.where((item) => item.text.trim().isNotEmpty).length;
    return (((completed + (_hasPhoto ? 1 : 0)) / 7) * 100).round();
  }

  @override
  void dispose() {
    for (final controller in _controllers) {
      controller.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Form(
      key: _formKey,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'Миний анкет',
            style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                  fontWeight: FontWeight.w800,
                ),
          ),
          const SizedBox(height: 16),
          _CompletionCard(completion: _completion),
          const SizedBox(height: 22),
          Center(
            child: InkWell(
              borderRadius: BorderRadius.circular(60),
              onTap: () => setState(() => _hasPhoto = !_hasPhoto),
              child: Container(
                width: 112,
                height: 112,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: const Color(0xFFF0EDFF),
                  border: Border.all(
                    color: const Color(0xFF5B3FD6),
                    width: 2,
                    strokeAlign: BorderSide.strokeAlignInside,
                  ),
                ),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Icon(
                      _hasPhoto ? Icons.check_circle : Icons.add_a_photo_outlined,
                      color: const Color(0xFF5B3FD6),
                      size: 32,
                    ),
                    const SizedBox(height: 6),
                    Text(_hasPhoto ? 'Зураг нэмэгдсэн' : 'Зураг нэмэх'),
                  ],
                ),
              ),
            ),
          ),
          const SizedBox(height: 18),
          const Text(
            '*  Заавал бөглөх',
            style: TextStyle(color: Color(0xFFDC2626)),
          ),
          const SizedBox(height: 12),
          _RequiredField(
            controller: _nameController,
            label: 'Овог нэр',
            icon: Icons.person_outline,
            onChanged: (_) => setState(() {}),
          ),
          _RequiredField(
            controller: _phoneController,
            label: 'Утасны дугаар',
            icon: Icons.phone_outlined,
            keyboardType: TextInputType.phone,
            onChanged: (_) => setState(() {}),
          ),
          _RequiredField(
            controller: _professionController,
            label: 'Мэргэжил',
            icon: Icons.business_center_outlined,
            onChanged: (_) => setState(() {}),
          ),
          _RequiredField(
            controller: _locationController,
            label: 'Байршил',
            icon: Icons.location_on_outlined,
            onChanged: (_) => setState(() {}),
          ),
          _RequiredField(
            controller: _salaryController,
            label: 'Хүсэж буй цалин',
            icon: Icons.payments_outlined,
            keyboardType: TextInputType.number,
            onChanged: (_) => setState(() {}),
          ),
          _RequiredField(
            controller: _experienceController,
            label: 'Ажлын туршлага',
            icon: Icons.description_outlined,
            maxLines: 4,
            onChanged: (_) => setState(() {}),
          ),
          const SizedBox(height: 8),
          FilledButton(
            onPressed: _saving ? null : _save,
            style: FilledButton.styleFrom(
              minimumSize: const Size.fromHeight(56),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
            ),
            child: Text(_saving ? 'Хадгалж байна...' : 'Анкетаа хадгалах'),
          ),
        ],
      ),
    );
  }

  Future<void> _save() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    setState(() => _saving = true);
    try {
      await ApiClient().saveSeeker({
        'full_name': _nameController.text.trim(),
        'phone': _phoneController.text.trim(),
        'profession': _professionController.text.trim(),
        'location': _locationController.text.trim(),
        'desired_salary': _salaryController.text.trim(),
        'experience': _experienceController.text.trim(),
      });
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Анкет хадгалагдлаа. Админ батална.')),
      );
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.toString())));
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }
}

class _CompletionCard extends StatelessWidget {
  const _CompletionCard({required this.completion});

  final int completion;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Row(
          children: [
            SizedBox(
              width: 68,
              height: 68,
              child: Stack(
                alignment: Alignment.center,
                children: [
                  SizedBox.expand(
                    child: CircularProgressIndicator(
                      value: completion / 100,
                      strokeWidth: 7,
                      strokeCap: StrokeCap.round,
                      backgroundColor: const Color(0xFFE5E0FA),
                      color: const Color(0xFF5B3FD6),
                    ),
                  ),
                  Text('$completion%', style: const TextStyle(fontWeight: FontWeight.w800)),
                ],
              ),
            ),
            const SizedBox(width: 16),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Анкетын бүрдүүлэлт',
                    style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800),
                  ),
                  const SizedBox(height: 7),
                  Text(
                    '$completion% бүрдсэн',
                    style: TextStyle(
                      color: completion == 100
                          ? const Color(0xFF16A34A)
                          : const Color(0xFF5B3FD6),
                    ),
                  ),
                  const SizedBox(height: 8),
                  LinearProgressIndicator(
                    value: completion / 100,
                    minHeight: 7,
                    borderRadius: BorderRadius.circular(99),
                    backgroundColor: const Color(0xFFE5E0FA),
                    color: const Color(0xFF5B3FD6),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class BusinessProfileForm extends StatefulWidget {
  const BusinessProfileForm({super.key});

  @override
  State<BusinessProfileForm> createState() => _BusinessProfileFormState();
}

class _BusinessProfileFormState extends State<BusinessProfileForm> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _categoryController = TextEditingController();
  final _phoneController = TextEditingController();
  final _locationController = TextEditingController();
  final _descriptionController = TextEditingController();
  bool _hasLogo = false;
  bool _saving = false;

  @override
  void dispose() {
    _nameController.dispose();
    _categoryController.dispose();
    _phoneController.dispose();
    _locationController.dispose();
    _descriptionController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Form(
      key: _formKey,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'Байгууллага бүртгэх',
            style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                  fontWeight: FontWeight.w800,
                ),
          ),
          const SizedBox(height: 16),
          const _VerificationCard(),
          const SizedBox(height: 22),
          Center(
            child: InkWell(
              borderRadius: BorderRadius.circular(22),
              onTap: () => setState(() => _hasLogo = !_hasLogo),
              child: Container(
                width: 132,
                height: 132,
                decoration: BoxDecoration(
                  color: const Color(0xFFF8F6FF),
                  borderRadius: BorderRadius.circular(22),
                  border: Border.all(
                    color: const Color(0xFF5B3FD6),
                    width: 2,
                  ),
                ),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Icon(
                      _hasLogo ? Icons.check_circle : Icons.apartment_rounded,
                      color: const Color(0xFF5B3FD6),
                      size: 40,
                    ),
                    const SizedBox(height: 8),
                    Text(_hasLogo ? 'Лого нэмэгдсэн' : 'Лого нэмэх'),
                  ],
                ),
              ),
            ),
          ),
          const SizedBox(height: 18),
          const Text(
            '*  Заавал бөглөх',
            style: TextStyle(color: Color(0xFFDC2626)),
          ),
          const SizedBox(height: 12),
          _RequiredField(
            controller: _nameController,
            label: 'Байгууллагын нэр',
            icon: Icons.apartment_outlined,
          ),
          _RequiredField(
            controller: _categoryController,
            label: 'Үйл ажиллагааны чиглэл',
            icon: Icons.business_center_outlined,
          ),
          _RequiredField(
            controller: _phoneController,
            label: 'Холбоо барих утас',
            icon: Icons.phone_outlined,
            keyboardType: TextInputType.phone,
          ),
          _RequiredField(
            controller: _locationController,
            label: 'Байршил',
            icon: Icons.location_on_outlined,
          ),
          _RequiredField(
            controller: _descriptionController,
            label: 'Байгууллагын танилцуулга',
            icon: Icons.description_outlined,
            maxLines: 4,
          ),
          const SizedBox(height: 8),
          FilledButton(
            onPressed: _saving ? null : _save,
            style: FilledButton.styleFrom(
              minimumSize: const Size.fromHeight(56),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
            ),
            child: Text(_saving ? 'Хадгалж байна...' : 'Байгууллагаа бүртгүүлэх'),
          ),
          const SizedBox(height: 12),
          OutlinedButton.icon(
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => const JobFormScreen()),
            ),
            style: OutlinedButton.styleFrom(
              minimumSize: const Size.fromHeight(56),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
            ),
            icon: const Icon(Icons.add),
            label: const Text('Зарын маягт харах'),
          ),
          const SizedBox(height: 8),
          const Text(
            'Байгууллага баталгаажсаны дараа зар оруулах боломж нээгдэнэ.',
            textAlign: TextAlign.center,
          ),
        ],
      ),
    );
  }

  Future<void> _save() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    setState(() => _saving = true);
    try {
      await ApiClient().saveBusiness({
        'name': _nameController.text.trim(),
        'category': _categoryController.text.trim(),
        'phone': _phoneController.text.trim(),
        'location': _locationController.text.trim(),
        'description': _descriptionController.text.trim(),
      });
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Байгууллага бүртгэгдлээ. Админ батална.')),
      );
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.toString())));
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }
}

class _VerificationCard extends StatelessWidget {
  const _VerificationCard();

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Row(
          children: [
            Container(
              width: 54,
              height: 54,
              decoration: const BoxDecoration(
                color: Color(0xFFF0EDFF),
                shape: BoxShape.circle,
              ),
              child: const Icon(
                Icons.verified_user_outlined,
                color: Color(0xFF5B3FD6),
                size: 30,
              ),
            ),
            const SizedBox(width: 14),
            const Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Баталгаажуулалт',
                    style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800),
                  ),
                  SizedBox(height: 4),
                  Text('Мэдээллийг админ шалгаж батална'),
                ],
              ),
            ),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
              decoration: BoxDecoration(
                color: const Color(0xFFFFF4D8),
                borderRadius: BorderRadius.circular(99),
              ),
              child: const Text(
                'Хүлээгдэж байна',
                style: TextStyle(color: Color(0xFFD97706), fontSize: 12),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _RequiredField extends StatelessWidget {
  const _RequiredField({
    required this.label,
    required this.icon,
    this.controller,
    this.onChanged,
    this.keyboardType,
    this.maxLines = 1,
  });

  final String label;
  final IconData icon;
  final TextEditingController? controller;
  final ValueChanged<String>? onChanged;
  final TextInputType? keyboardType;
  final int maxLines;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: TextFormField(
        controller: controller,
        onChanged: onChanged,
        keyboardType: keyboardType,
        maxLines: maxLines,
        decoration: InputDecoration(
          labelText: label,
          prefixIcon: Container(
            margin: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: const Color(0xFFF0EDFF),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Icon(icon, color: const Color(0xFF5B3FD6)),
          ),
          suffixText: '*',
          suffixStyle: const TextStyle(color: Color(0xFFDC2626)),
          filled: true,
          fillColor: Colors.white,
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(16),
            borderSide: const BorderSide(color: Color(0xFFE4E2EC)),
          ),
          enabledBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(16),
            borderSide: const BorderSide(color: Color(0xFFE4E2EC)),
          ),
        ),
        validator: (value) {
          final text = value?.trim() ?? '';
          if (text.isEmpty) return '$label оруулна уу.';
          if (keyboardType == TextInputType.phone && text.length < 8) {
            return 'Утасны дугаараа зөв оруулна уу.';
          }
          return null;
        },
      ),
    );
  }
}
