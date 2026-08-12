import 'package:flutter/material.dart';

import '../services/api_client.dart';
import '../services/session_store.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({required this.onLoggedIn, super.key});

  final VoidCallback onLoggedIn;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _api = ApiClient();
  final _session = const SessionStore();
  final _telegramId = TextEditingController();
  final _code = TextEditingController();
  bool _codeSent = false;
  bool _busy = false;

  @override
  void dispose() {
    _telegramId.dispose();
    _code.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(24, 48, 24, 24),
          children: [
            const Text(
              'ServiGo',
              style: TextStyle(
                color: Color(0xFF5B3FD6),
                fontSize: 38,
                fontWeight: FontWeight.w900,
              ),
            ),
            const SizedBox(height: 18),
            Text(
              'Telegram-аар нэвтрэх',
              style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                    fontWeight: FontWeight.w800,
                  ),
            ),
            const SizedBox(height: 8),
            const Text(
              'Эхлээд ServiGo bot-д /start илгээгээд Telegram numeric ID-гаа оруулна уу.',
            ),
            const SizedBox(height: 26),
            TextField(
              controller: _telegramId,
              keyboardType: TextInputType.number,
              enabled: !_codeSent && !_busy,
              decoration: InputDecoration(
                labelText: 'Telegram ID',
                prefixIcon: const Icon(Icons.telegram),
                filled: true,
                fillColor: Colors.white,
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(16)),
              ),
            ),
            if (_codeSent) ...[
              const SizedBox(height: 14),
              TextField(
                controller: _code,
                keyboardType: TextInputType.number,
                maxLength: 6,
                autofocus: true,
                decoration: InputDecoration(
                  labelText: '6 оронтой код',
                  prefixIcon: const Icon(Icons.lock_outline),
                  filled: true,
                  fillColor: Colors.white,
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(16)),
                ),
              ),
            ],
            const SizedBox(height: 14),
            FilledButton(
              onPressed: _busy ? null : (_codeSent ? _verify : _request),
              style: FilledButton.styleFrom(
                minimumSize: const Size.fromHeight(56),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
              ),
              child: _busy
                  ? const SizedBox(
                      width: 22,
                      height: 22,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : Text(_codeSent ? 'Нэвтрэх' : 'Код авах'),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _request() async {
    final id = int.tryParse(_telegramId.text.trim());
    if (id == null || id <= 0) return _error('Telegram ID-гаа зөв оруулна уу.');
    await _run(() async {
      await _api.requestLoginCode(id);
      setState(() => _codeSent = true);
    });
  }

  Future<void> _verify() async {
    final id = int.tryParse(_telegramId.text.trim());
    if (id == null || _code.text.trim().length != 6) {
      return _error('6 оронтой кодоо оруулна уу.');
    }
    await _run(() async {
      final token = await _api.verifyLoginCode(id, _code.text.trim());
      await _session.saveSession(token: token, telegramId: id.toString());
      widget.onLoggedIn();
    });
  }

  Future<void> _run(Future<void> Function() action) async {
    setState(() => _busy = true);
    try {
      await action();
    } catch (error) {
      _error(error.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _error(String message) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }
}
