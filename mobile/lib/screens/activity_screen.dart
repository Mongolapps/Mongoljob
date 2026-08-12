import 'package:flutter/material.dart';

import '../models/user_role.dart';

class ActivityScreen extends StatelessWidget {
  const ActivityScreen({required this.role, super.key});

  final UserRole role;

  @override
  Widget build(BuildContext context) {
    final employer = role == UserRole.employer;
    return Scaffold(
      appBar: AppBar(
        title: Text(
          employer ? 'Миний зарууд' : 'Миний үйлдэл',
          style: const TextStyle(fontWeight: FontWeight.w800),
        ),
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(20, 8, 20, 28),
        children: [
          _Summary(role: role),
          const SizedBox(height: 18),
          if (employer) ...[
            const _SectionTitle(title: 'Зарын төлөв'),
            const SizedBox(height: 10),
            const _StatusTile(
              icon: Icons.hourglass_top_rounded,
              color: Color(0xFFF59E0B),
              title: 'Админ шалгаж байна',
              subtitle: 'Илгээсэн зарууд энд харагдана.',
              count: '0',
            ),
            const SizedBox(height: 10),
            const _StatusTile(
              icon: Icons.check_circle_outline,
              color: Color(0xFF16A34A),
              title: 'Идэвхтэй зар',
              subtitle: 'Нийтлэгдсэн ажлын зарууд.',
              count: '0',
            ),
            const SizedBox(height: 10),
            const _StatusTile(
              icon: Icons.people_alt_outlined,
              color: Color(0xFF5B3FD6),
              title: 'Сонирхсон хүмүүс',
              subtitle: 'Match хүсэлт илгээсэн ажил хайгчид.',
              count: '0',
            ),
          ] else ...[
            const _SectionTitle(title: 'Ажил хайлтын төлөв'),
            const SizedBox(height: 10),
            const _StatusTile(
              icon: Icons.bookmark_outline,
              color: Color(0xFF5B3FD6),
              title: 'Хадгалсан зар',
              subtitle: 'Дараа үзэхээр хадгалсан ажлууд.',
              count: '0',
            ),
            const SizedBox(height: 10),
            const _StatusTile(
              icon: Icons.schedule_rounded,
              color: Color(0xFFF59E0B),
              title: 'Хариу хүлээж буй',
              subtitle: 'Ажил олгогчийн шийдвэр хүлээж байна.',
              count: '0',
            ),
            const SizedBox(height: 10),
            const _StatusTile(
              icon: Icons.handshake_outlined,
              color: Color(0xFF16A34A),
              title: 'Match болсон',
              subtitle: 'Хоёр тал харилцан зөвшөөрсөн.',
              count: '0',
            ),
          ],
          const SizedBox(height: 26),
          const _EmptyActivity(),
        ],
      ),
    );
  }
}

class _Summary extends StatelessWidget {
  const _Summary({required this.role});

  final UserRole role;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [Color(0xFF5B3FD6), Color(0xFF7C3AED)],
        ),
        borderRadius: BorderRadius.circular(22),
      ),
      child: Row(
        children: [
          const Icon(Icons.insights_rounded, color: Colors.white, size: 40),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  role == UserRole.employer ? 'Ажил олгогчийн самбар' : 'Миний самбар',
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 19,
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 5),
                const Text(
                  'Таны бүх үйлдэл нэг дор харагдана.',
                  style: TextStyle(color: Color(0xFFEDE9FE)),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _SectionTitle extends StatelessWidget {
  const _SectionTitle({required this.title});
  final String title;

  @override
  Widget build(BuildContext context) {
    return Text(
      title,
      style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
    );
  }
}

class _StatusTile extends StatelessWidget {
  const _StatusTile({
    required this.icon,
    required this.color,
    required this.title,
    required this.subtitle,
    required this.count,
  });

  final IconData icon;
  final Color color;
  final String title;
  final String subtitle;
  final String count;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: ListTile(
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
        leading: Container(
          width: 46,
          height: 46,
          decoration: BoxDecoration(
            color: color.withValues(alpha: 0.1),
            borderRadius: BorderRadius.circular(14),
          ),
          child: Icon(icon, color: color),
        ),
        title: Text(title, style: const TextStyle(fontWeight: FontWeight.w700)),
        subtitle: Text(subtitle),
        trailing: Container(
          width: 34,
          height: 34,
          alignment: Alignment.center,
          decoration: const BoxDecoration(
            color: Color(0xFFF0EDFF),
            shape: BoxShape.circle,
          ),
          child: Text(count, style: const TextStyle(fontWeight: FontWeight.w800)),
        ),
      ),
    );
  }
}

class _EmptyActivity extends StatelessWidget {
  const _EmptyActivity();

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        const Icon(Icons.inbox_outlined, size: 52, color: Colors.grey),
        const SizedBox(height: 10),
        Text(
          'Одоогоор шинэ үйлдэл алга',
          style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 5),
        const Text('Нэвтэрсний дараа таны бодит мэдээлэл энд шинэчлэгдэнэ.'),
      ],
    );
  }
}
