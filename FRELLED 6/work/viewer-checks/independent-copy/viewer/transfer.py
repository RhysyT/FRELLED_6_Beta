"""Shader remapping coordinates, using the original export's fixed log offset."""
import math


def coordinates(settings, low, high):
    a, b = settings['low'], settings['high']
    if settings['log']:
        boost = abs(a) + 1e-10 if a <= 0 else 0.0
        a, b, low, high = (math.log10(v + boost) for v in (a, b, low, high))
    return (low - a) / (b - a), (high - a) / (b - a)
