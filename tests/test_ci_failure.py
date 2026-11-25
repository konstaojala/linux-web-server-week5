def test_intentional_ci_failure():
    # Demonstrate that failing tests block deployment.
    assert 1 == 2, "Intentional CI failure"
