class AppConfig {
  const AppConfig._();

  static const apiBaseUrl = String.fromEnvironment(
    'SERVIGO_API_URL',
    defaultValue: '',
  );

  static Uri get validatedApiBaseUri {
    final value = apiBaseUrl.trim();
    final uri = Uri.tryParse(value);
    if (uri == null ||
        !uri.hasScheme ||
        !uri.hasAuthority ||
        (uri.scheme != 'https' && uri.scheme != 'http')) {
      throw StateError(
        'SERVIGO_API_URL тохируулаагүй эсвэл буруу байна. '
        'Аппыг --dart-define=SERVIGO_API_URL=https://... утгатай build хийнэ үү.',
      );
    }
    return uri;
  }
}
