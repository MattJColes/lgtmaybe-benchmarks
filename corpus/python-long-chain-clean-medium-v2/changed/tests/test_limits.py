from eventbox.acknowledgement import connection_timeout


def test_client_connection_limits():
    assert connection_timeout(priority=True) == 2
    assert connection_timeout(priority=False) == 5
