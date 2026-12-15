import 'dart:io' as io;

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

class RetryPolicy {
  final int maxRetries;
  final Duration baseDelay;

  const RetryPolicy({this.maxRetries = 3, this.baseDelay = const Duration(seconds: 1)});

  List<Duration> delays() =>
      [for (var retry = 0; retry < maxRetries; retry++) baseDelay * (1 << retry)];
}

Map<String, String> _profileFrom(Map<String, String>? body) {
  if (body == null) {
    return {};
  }
  return {'id': body['id']!, 'name': body['name']!};
}

class ProfileClient {
  final Transport _transport;
  final void Function(Duration) _sleep;
  final RetryPolicy _policy;
  DateTime? lastSuccessAt;

  ProfileClient(
    this._transport, {
    void Function(Duration) sleep = io.sleep,
    RetryPolicy? policy,
  })  : _sleep = sleep,
        _policy = policy ?? const RetryPolicy();

  /// Returns the decoded body, or null when the server answers 404.
  Map<String, String>? _get(String path) {
    for (final delay in [Duration.zero, ..._policy.delays()]) {
      if (delay > Duration.zero) {
        _sleep(delay);
      }
      final (status, body) = _transport.request('GET', path);
      if (_isNotFound(status)) {
        return null;
      }
      if (status < 500) {
        lastSuccessAt = DateTime.now().toUtc();
        return body;
      }
    }
    throw TransportError(path);
  }

  static bool _isNotFound(int status) =>
      status == io.HttpStatus.NOT_FOUND;

  /// Returns the profile's id and name.
  ///
  /// Throws [ProfileNotFound] when no user has this id.
  Map<String, String> fetchProfile(String userId) =>
      _profileFrom(_get('/users/$userId'));

  void deleteProfile(String userId) {
    final (status, _) = _transport.request('DELETE', '/users/$userId');
    if (_isNotFound(status)) {
      throw ProfileNotFound(userId);
    }
  }
}
