"""Dans une valeur par defaut, ni decalage ni comparaison n'ouvre de paire."""


def reserve(size=1 << 20, strict=LIMIT > 0, label=""):
    return size, strict, label


def window(low=FIRST < LAST, high=LAST, name=None):
    return low, high, name
