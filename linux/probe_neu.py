"""PROBE für die Abdeckung (nicht mergen): neuer Code ohne Test."""


def ungetestet(x):
    if x > 10:
        y = x * 2
    elif x > 5:
        y = x * 3
    else:
        y = x * 4
    z = y + 1
    w = z + 2
    return w
