import 'package:flutter_test/flutter_test.dart';
import 'package:servigo_mobile/models/job.dart';

void main() {
  test('job parses public API payload', () {
    final job = Job.fromJson({
      'id': 7,
      'title': 'Flutter хөгжүүлэгч',
      'category': '💻 IT',
      'salary': '3,500,000₮',
      'location': 'Улаанбаатар',
      'schedule': 'Бүтэн цаг',
      'job_type': 'full_time',
      'requirements': 'Flutter',
      'plan': 'vip',
      'company': 'ServiGo',
      'business_verified': 1,
    });

    expect(job.id, 7);
    expect(job.isVip, isTrue);
    expect(job.businessVerified, isTrue);
  });
}
