import 'package:flutter/material.dart';

import '../models/job.dart';
import 'match_screen.dart';

class JobDetailScreen extends StatelessWidget {
  const JobDetailScreen({required this.job, super.key});

  final Job job;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Зарын дэлгэрэнгүй')),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          if (job.isVip)
            const Chip(
              avatar: Icon(Icons.star_rounded, size: 18),
              label: Text('VIP зар'),
            ),
          const SizedBox(height: 8),
          Text(job.title, style: Theme.of(context).textTheme.headlineMedium),
          const SizedBox(height: 8),
          Row(
            children: [
              Flexible(child: Text(job.company)),
              if (job.businessVerified) ...[
                const SizedBox(width: 5),
                Icon(
                  Icons.verified_rounded,
                  size: 18,
                  color: Theme.of(context).colorScheme.primary,
                ),
              ],
            ],
          ),
          const SizedBox(height: 8),
          Text(
            job.salary,
            style: Theme.of(context).textTheme.titleLarge?.copyWith(
                  color: Theme.of(context).colorScheme.primary,
                  fontWeight: FontWeight.w700,
                ),
          ),
          const SizedBox(height: 24),
          _Info(icon: Icons.category_outlined, value: job.category),
          _Info(icon: Icons.location_on_outlined, value: job.location),
          _Info(icon: Icons.schedule_outlined, value: job.schedule),
          const SizedBox(height: 24),
          Text('Тавигдах шаардлага', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 8),
          Text(job.requirements),
          const SizedBox(height: 32),
          FilledButton.icon(
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => MatchScreen(job: job)),
            ),
            icon: const Icon(Icons.handshake_outlined),
            label: const Text('Match шалгах'),
          ),
          const SizedBox(height: 8),
          const Text(
            'Тохирлын урьдчилсан үнэлгээг харах боломжтой.',
            textAlign: TextAlign.center,
          ),
        ],
      ),
    );
  }
}

class _Info extends StatelessWidget {
  const _Info({required this.icon, required this.value});

  final IconData icon;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        children: [
          Icon(icon, size: 21),
          const SizedBox(width: 12),
          Expanded(child: Text(value)),
        ],
      ),
    );
  }
}
