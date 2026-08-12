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
      id: _asInt(json['id']),
      title: _asText(json['title']),
      category: _asText(json['category']),
      salary: _asText(json['salary']),
      location: _asText(json['location']),
      schedule: _asText(json['schedule']),
      jobType: _asText(json['job_type']),
      requirements: _asText(json['requirements']),
      plan: _asText(json['plan'], fallback: 'free'),
      company: _asText(json['company']),
      businessVerified: _asBool(json['business_verified']),
    );
  }

  static String _asText(dynamic value, {String fallback = ''}) {
    if (value == null) return fallback;
    if (value is List) {
      return value.map((item) => item.toString()).join(', ');
    }
    return value.toString();
  }

  static int _asInt(dynamic value) {
    if (value is int) return value;
    return int.tryParse(value?.toString() ?? '') ?? 0;
  }

  static bool _asBool(dynamic value) {
    if (value is bool) return value;
    if (value is num) return value != 0;
    return value?.toString().toLowerCase() == 'true';
  }
}
