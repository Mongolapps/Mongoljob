class Job {
  const Job({
    required this.id,
    required this.title,
    required this.category,
    required this.salary,
    required this.location,
    required this.schedule,
    required this.jobType,
    required this.requirements,
    required this.plan,
    required this.company,
    required this.businessVerified,
  });

  final int id;
  final String title;
  final String category;
  final String salary;
  final String location;
  final String schedule;
  final String jobType;
  final String requirements;
  final String plan;
  final String company;
  final bool businessVerified;

  bool get isVip => plan == 'vip' || plan == 'premium';

  factory Job.fromJson(Map<String, dynamic> json) {
    return Job(
      id: json['id'] as int,
      title: json['title'] as String? ?? '',
      category: json['category'] as String? ?? '',
      salary: json['salary'] as String? ?? '',
      location: json['location'] as String? ?? '',
      schedule: json['schedule'] as String? ?? '',
      jobType: json['job_type'] as String? ?? '',
      requirements: json['requirements'] as String? ?? '',
      plan: json['plan'] as String? ?? 'free',
      company: json['company'] as String? ?? '',
      businessVerified: (json['business_verified'] as int? ?? 0) == 1,
    );
  }
}
