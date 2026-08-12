import 'package:flutter/material.dart';

import '../models/user_role.dart';
import 'activity_screen.dart';
import 'jobs_screen.dart';
import 'profile_screen.dart';
import '../services/api_client.dart';
import '../services/session_store.dart';

class HomeShell extends StatefulWidget {
  const HomeShell({required this.onLoggedOut, super.key});

  final VoidCallback onLoggedOut;

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _index = 0;
  UserRole _role = UserRole.seeker;

  @override
  Widget build(BuildContext context) {
    final pages = [
      const JobsScreen(),
      ActivityScreen(role: _role),
      ProfileScreen(
        role: _role,
        onRoleChanged: (role) => setState(() => _role = role),
        onLogout: _logout,
      ),
    ];
    return Scaffold(
      body: IndexedStack(index: _index, children: pages),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (index) => setState(() => _index = index),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.work_outline),
            selectedIcon: Icon(Icons.work),
            label: 'Ажлын зар',
          ),
          NavigationDestination(
            icon: Icon(Icons.dashboard_outlined),
            selectedIcon: Icon(Icons.dashboard),
            label: 'Самбар',
          ),
          NavigationDestination(
            icon: Icon(Icons.person_outline),
            selectedIcon: Icon(Icons.person),
            label: 'Миний хэсэг',
          ),
        ],
      ),
    );
  }

  Future<void> _logout() async {
    await ApiClient().logout();
    await const SessionStore().clear();
    widget.onLoggedOut();
  }
}
