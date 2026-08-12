import 'package:flutter/material.dart';

import '../models/job.dart';
import '../services/api_client.dart';
import 'job_detail_screen.dart';

class JobsScreen extends StatefulWidget {
  const JobsScreen({super.key});

  @override
  State<JobsScreen> createState() => _JobsScreenState();
}

class _JobsScreenState extends State<JobsScreen> {
  final _api = ApiClient();
  final _searchController = TextEditingController();
  late Future<List<Job>> _jobs;
  String? _jobType;
  final Set<int> _favoriteJobIds = {};

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  void initState() {
    super.initState();
    _reload();
  }

  void _reload() {
    _jobs = _api.fetchJobs(
      jobType: _jobType,
      search: _searchController.text,
    );
  }

  void _selectType(String? type) {
    setState(() {
      _jobType = type;
      _reload();
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        toolbarHeight: 78,
        title: const Text(
          'ServiGo',
          style: TextStyle(
            color: Color(0xFF5B3FD6),
            fontSize: 30,
            fontWeight: FontWeight.w900,
            letterSpacing: -1.2,
          ),
        ),
      ),
      body: RefreshIndicator(
        onRefresh: () async => setState(_reload),
        child: CustomScrollView(
          physics: const AlwaysScrollableScrollPhysics(),
          slivers: [
            SliverToBoxAdapter(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(20, 12, 20, 20),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Танд тохирох ажил',
                      style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                            fontWeight: FontWeight.w800,
                            letterSpacing: -0.8,
                          ),
                    ),
                    const SizedBox(height: 6),
                    const Text('Шинэ боломжоо өнөөдөр олоорой.'),
                    const SizedBox(height: 18),
                    SearchBar(
                      controller: _searchController,
                      hintText: 'Ажил, байгууллага, байршлаар хайх',
                      leading: const Icon(Icons.search),
                      trailing: [
                        if (_searchController.text.isNotEmpty)
                          IconButton(
                            onPressed: () {
                              _searchController.clear();
                              setState(_reload);
                            },
                            icon: const Icon(Icons.close),
                          ),
                      ],
                      onSubmitted: (_) => setState(_reload),
                      elevation: const MaterialStatePropertyAll(1),
                      backgroundColor: const MaterialStatePropertyAll(Colors.white),
                      padding: const MaterialStatePropertyAll(
                        EdgeInsets.symmetric(horizontal: 16),
                      ),
                    ),
                    const SizedBox(height: 14),
                    Wrap(
                      spacing: 8,
                      children: [
                        ChoiceChip(
                          label: const Text('Бүгд'),
                          selected: _jobType == null,
                          onSelected: (_) => _selectType(null),
                        ),
                        ChoiceChip(
                          label: const Text('Байнгын'),
                          selected: _jobType == 'full_time',
                          onSelected: (_) => _selectType('full_time'),
                        ),
                        ChoiceChip(
                          label: const Text('Цагийн'),
                          selected: _jobType == 'part_time',
                          onSelected: (_) => _selectType('part_time'),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
            FutureBuilder<List<Job>>(
              future: _jobs,
              builder: (context, snapshot) {
                if (snapshot.connectionState == ConnectionState.waiting) {
                  return const SliverFillRemaining(
                    child: Center(child: CircularProgressIndicator()),
                  );
                }
                if (snapshot.hasError) {
                  return SliverFillRemaining(
                    child: _Message(
                      icon: Icons.cloud_off_outlined,
                      text: 'Сервертэй холбогдож чадсангүй.',
                      action: 'Дахин оролдох',
                      onPressed: () => setState(_reload),
                    ),
                  );
                }
                final jobs = snapshot.data ?? const [];
                if (jobs.isEmpty) {
                  return const SliverFillRemaining(
                    child: _Message(
                      icon: Icons.work_outline,
                      text: 'Одоогоор тохирох зар алга.',
                    ),
                  );
                }
                return SliverPadding(
                  padding: const EdgeInsets.fromLTRB(20, 0, 20, 28),
                  sliver: SliverList.separated(
                    itemCount: jobs.length,
                    separatorBuilder: (_, __) => const SizedBox(height: 12),
                    itemBuilder: (context, index) {
                      final job = jobs[index];
                      return _JobCard(
                        job: job,
                        isFavorite: _favoriteJobIds.contains(job.id),
                        onFavorite: () => setState(() {
                          if (!_favoriteJobIds.add(job.id)) {
                            _favoriteJobIds.remove(job.id);
                          }
                        }),
                      );
                    },
                  ),
                );
              },
            ),
          ],
        ),
      ),
    );
  }
}

class _JobCard extends StatelessWidget {
  const _JobCard({
    required this.job,
    required this.isFavorite,
    required this.onFavorite,
  });

  final Job job;
  final bool isFavorite;
  final VoidCallback onFavorite;

  @override
  Widget build(BuildContext context) {
    final card = Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(20),
        onTap: () => Navigator.of(context).push(
          MaterialPageRoute(builder: (_) => JobDetailScreen(job: job)),
        ),
        child: Padding(
          padding: const EdgeInsets.all(18),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _CompanyMark(category: job.category),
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
                        const SizedBox(height: 6),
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
                      ],
                    ),
                  ),
                  IconButton(
                    tooltip: 'Хадгалах',
                    onPressed: onFavorite,
                    icon: Icon(
                      isFavorite ? Icons.bookmark : Icons.bookmark_border,
                      color: const Color(0xFF5B3FD6),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              Text(
                job.salary,
                style: const TextStyle(
                  color: Color(0xFF5B3FD6),
                  fontSize: 21,
                  fontWeight: FontWeight.w800,
                ),
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  const Icon(Icons.location_on_outlined, size: 19, color: Colors.grey),
                  const SizedBox(width: 6),
                  Expanded(child: Text('${job.location}  •  ${job.schedule}')),
                ],
              ),
              const Divider(height: 28),
              Row(
                children: [
                  Chip(
                    visualDensity: VisualDensity.compact,
                    side: BorderSide.none,
                    backgroundColor: const Color(0xFFF0EDFF),
                    label: Text(job.category),
                  ),
                  const Spacer(),
                  if (job.isVip)
                    const Chip(
                      avatar: Icon(Icons.star_rounded, size: 18, color: Colors.amber),
                      label: Text('VIP зар'),
                      side: BorderSide.none,
                      backgroundColor: Color(0xFFFFF7E6),
                    ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
    if (!job.isVip) return card;
    return Container(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(22),
        gradient: const LinearGradient(
          colors: [Color(0xFF7C3AED), Color(0xFF38BDF8)],
        ),
      ),
      padding: const EdgeInsets.all(2.5),
      child: card,
    );
  }
}

class _CompanyMark extends StatelessWidget {
  const _CompanyMark({required this.category});

  final String category;

  @override
  Widget build(BuildContext context) {
    final icon = category.contains('IT')
        ? Icons.code_rounded
        : category.contains('Барилга')
            ? Icons.apartment_rounded
            : Icons.business_center_rounded;
    return Container(
      width: 52,
      height: 52,
      decoration: BoxDecoration(
        color: const Color(0xFFF0EDFF),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Icon(icon, color: const Color(0xFF5B3FD6), size: 28),
    );
  }
}

class _Message extends StatelessWidget {
  const _Message({required this.icon, required this.text, this.action, this.onPressed});

  final IconData icon;
  final String text;
  final String? action;
  final VoidCallback? onPressed;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 52),
            const SizedBox(height: 12),
            Text(text, textAlign: TextAlign.center),
            if (action != null) ...[
              const SizedBox(height: 12),
              TextButton(onPressed: onPressed, child: Text(action!)),
            ],
          ],
        ),
      ),
    );
  }
}
