import 'package:flutter/material.dart';

import '../services/session_store.dart';
import 'home_shell.dart';
import 'login_screen.dart';

class AuthGate extends StatefulWidget {
  const AuthGate({super.key});

  @override
  State<AuthGate> createState() => _AuthGateState();
}

class _AuthGateState extends State<AuthGate> {
  final _session = const SessionStore();
  late Future<String?> _token;

  @override
  void initState() {
    super.initState();
    _token = _session.readToken();
  }

  void _refresh() => setState(() => _token = _session.readToken());

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<String?>(
      future: _token,
      builder: (context, snapshot) {
        if (snapshot.connectionState != ConnectionState.done) {
          return const Scaffold(body: Center(child: CircularProgressIndicator()));
        }
        if (snapshot.data == null) {
          return LoginScreen(onLoggedIn: _refresh);
        }
        return HomeShell(onLoggedOut: _refresh);
      },
    );
  }
}
