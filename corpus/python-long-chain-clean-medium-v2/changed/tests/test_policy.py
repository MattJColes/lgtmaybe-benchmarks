from eventbox.acknowledgement import acknowledgement_deadline


def test_webhook_acknowledgement_deadline():
    assert acknowledgement_deadline() == 10
