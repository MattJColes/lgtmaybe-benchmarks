import 'dart:io' as io;

const maxAttempts = 3;

abstract interface class Transport {
  (int, Map<String, String>) request(String method, String path);
}

class TransportError implements Exception {
  final String path;

  const TransportError(this.path);
}

class ProfileNotFound implements Exception {
  final String userId;

  const ProfileNotFound(this.userId);
}

DateTime utcNow() => DateTime.now().toUtc();

@Deprecated('use utcNow')
DateTime legacyNow() => DateTime.now();

Map<String, String> _profileFrom(Map<String, String>? body) {
  if (body == null) {
    return {};
  }
  return {'id': body['id']!, 'name': body['name']!};
}

class ProfileClient {
  final Transport _transport;
  final void Function(Duration) _sleep;
  DateTime? lastSuccessAt;

  ProfileClient(this._transport, {void Function(Duration) sleep = io.sleep})
      : _sleep = sleep;

  /// Returns the decoded body, or null when the server answers 404.
  Map<String, String>? _get(String path) {
    for (var attempt = 0; attempt < maxAttempts; attempt++) {
      if (attempt > 0) {
        _sleep(Duration(seconds: 1 << (attempt - 1)));
      }
      final (status, body) = _transport.request('GET', path);
      if (status == 404) {
        return null;
      }
      if (status < 500) {
        lastSuccessAt = utcNow();
        return body;
      }
    }
    throw TransportError(path);
  }

  Map<String, String> fetchProfile(String userId) =>
      _profileFrom(_get('/users/$userId'));

  void deleteProfile(String userId) {
    final (status, _) = _transport.request('DELETE', '/users/$userId');
    if (status == 404) {
      throw ProfileNotFound(userId);
    }
  }
}
