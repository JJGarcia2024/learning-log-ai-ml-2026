def thrust(mass, speed):
    # variable mass and speed
    # mass = mass
    # speed = speed
    thrust = mass * speed
    return thrust


def test_answer():
    # assert func(4) == 12000
    assert thrust(4, 3000) == 12000
