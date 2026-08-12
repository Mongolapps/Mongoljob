import 'package:flutter/material.dart';

import '../models/job.dart';
import '../services/api_client.dart';

class MatchScreen extends StatefulWidget {
  const MatchScreen({
    required this.job,
    this.score = 92,
    super.key,
  });

  final Job job;
  final int score;

  @override
  State<MatchScreen> createState() => _MatchScreenState();
}

class _MatchScreenState extends State<MatchScreen> {
  bool _sending = false;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Match', style: TextStyle(fontWeight: FontWeight.w800)),
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(20, 8, 20, 28),
        children: [
          Center(child: _ScoreRing(score: widget.score)),
          const SizedBox(height: 24),
          _MatchJobCard(job: widget.job),
          const SizedBox(height: 14),
          const _ReasonsCard(),
          const SizedBox(height: 14),
          const _StatusCard(),
          const SizedBox(height: 20),
          FilledButton.icon(
            onPressed: _sending ? null : _send,
            style: FilledButton.styleFrom(
              minimumSize: const Size.fromHeight(56),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
            ),
            icon: const Icon(Icons.favorite_border_rounded),
            label: Text(_sending ? 'Илгээж байна...' : 'Сонирхож байна'),
          ),
          const SizedBox(height: 10),
          Text(
            'Зар #${widget.job.id}',
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      ),
    );
  }

  Future<void> _send() async {
    setState(() => _sending = true);
    try {
      await ApiClient().createMatch(widget.job.id);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Match хүсэлт ажил олгогчид илгээгдлээ.')),
      );
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.toString())));
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }
}

class _ScoreRing extends StatelessWidget {
  const _ScoreRing({required this.score});

  final int score;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 190,
      height: 190,
      child: Stack(
        alignment: Alignment.center,
        children: [
          SizedBox.expand(
            child: CircularProgressIndicator(
              value: score / 100,
              strokeWidth: 13,
              strokeCap: StrokeCap.round,
              backgroundColor: const Color(0xFFE7E1FF),
              color: const Color(0xFF5B3FD6),
            ),
          ),
          Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                '$score%',
                style: const TextStyle(
                  color: Color(0xFF5B3FD6),
                  fontSize: 48,
                  fontWeight: FontWeight.w800,
                ),
              ),
              const Text(
                'тохирол',
                style: TextStyle(
                  color: Color(0xFF5B3FD6),
                  fontSize: 18,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _MatchJobCard extends StatelessWidget {
  const _MatchJobCard({required this.job});

  final Job job;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Row(
          children: [
            Container(
              width: 68,
              height: 68,
              decoration: BoxDecoration(
                color: const Color(0xFF5B3FD6),
                borderRadius: BorderRadius.circular(18),
              ),
              child: const Icon(Icons.handshake_rounded, color: Colors.white, size: 34),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    job.title,
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.w800,
                        ),
                  ),
                  const SizedBox(height: 5),
                  Row(
                    children: [
                      Flexible(child: Text(job.company)),
                      if (job.businessVerified) ...[
                        const SizedBox(width: 4),
                        const Icon(
                          Icons.verified_rounded,
                          size: 17,
                          color: Color(0xFF5B3FD6),
                        ),
                      ],
                    ],
                  ),
                  const SizedBox(height: 7),
                  Text(
                    job.salary,
                    style: const TextStyle(
                      color: Color(0xFF5B3FD6),
                      fontSize: 19,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 5),
                  Text('${job.location} • ${job.schedule}'),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _ReasonsCard extends StatelessWidget {
  const _ReasonsCard();

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Яагаад тохирсон бэ?',
              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w800,
                  ),
            ),
            const SizedBox(height: 12),
            const _Reason(text: 'Мэргэжил тохирсон'),
            const _Reason(text: 'Байршил тохирсон'),
            const _Reason(text: 'Цалингийн санал тохирсон', hasDivider: false),
          ],
        ),
      ),
    );
  }
}

class _Reason extends StatelessWidget {
  const _Reason({required this.text, this.hasDivider = true});

  final String text;
  final bool hasDivider;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 9),
          child: Row(
            children: [
              const Icon(Icons.check_circle, color: Color(0xFF16A34A)),
              const SizedBox(width: 12),
              Text(text),
            ],
          ),
        ),
        if (hasDivider) const Divider(height: 1),
      ],
    );
  }
}

class _StatusCard extends StatelessWidget {
  const _StatusCard();

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Match төлөв',
              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w800,
                  ),
            ),
            const SizedBox(height: 16),
            const _StatusRow(
              icon: Icons.check_circle,
              color: Color(0xFF16A34A),
              title: 'Та сонирхсон',
              badge: 'Сонирхсон',
              badgeColor: Color(0xFFE7F7EC),
            ),
            const SizedBox(height: 18),
            const _StatusRow(
              icon: Icons.schedule_rounded,
              color: Color(0xFFF59E0B),
              title: 'Ажил олгогчийн хариуг хүлээж байна',
              badge: 'Хүлээгдэж байна',
              badgeColor: Color(0xFFFFF4D8),
            ),
          ],
        ),
      ),
    );
  }
}

class _StatusRow extends StatelessWidget {
  const _StatusRow({
    required this.icon,
    required this.color,
    required this.title,
    required this.badge,
    required this.badgeColor,
  });

  final IconData icon;
  final Color color;
  final String title;
  final String badge;
  final Color badgeColor;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Icon(icon, color: color, size: 28),
        const SizedBox(width: 12),
        Expanded(child: Text(title, style: const TextStyle(fontWeight: FontWeight.w600))),
        const SizedBox(width: 8),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
          decoration: BoxDecoration(
            color: badgeColor,
            borderRadius: BorderRadius.circular(99),
          ),
          child: Text(badge, style: TextStyle(color: color, fontSize: 12)),
        ),
      ],
    );
  }
}
