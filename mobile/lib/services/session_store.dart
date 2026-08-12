import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class SessionStore {
  const SessionStore();

  static const _tokenKey = 'servigo_access_token';
  static const _telegramIdKey = 'servigo_telegram_id';
  static const _storage = FlutterSecureStorage(
    aOptions: AndroidOptions(encryptedSharedPreferences: true),
  );

  Future<String?> readToken() => _storage.read(key: _tokenKey);

  Future<String?> readTelegramId() => _storage.read(key: _telegramIdKey);

  Future<void> saveSession({required String token, required String telegramId}) async {
    await _storage.write(key: _tokenKey, value: token);
    await _storage.write(key: _telegramIdKey, value: telegramId);
  }

  Future<void> clear() async {
    await _storage.delete(key: _tokenKey);
    await _storage.delete(key: _telegramIdKey);
  }
}
