# Calculates the angular distance between two points on the sky. Inputs and outputs are in degrees.

# Script imported as a function in FindObjectDistance.py; MiriadFullButton.py

import astropy
import numpy
import astropy.units as u
from astropy.coordinates import AltAz, EarthLocation, SkyCoord, Angle
from astropy.time import Time
import warnings

# Taken from astropy source code (later verison, this since this not included in 3.2.2; modified to assume inputs are radians)
def angular_separation(lon1, lat1, lon2, lat2):
    lon1 = numpy.radians(lon1)
    lon2 = numpy.radians(lon2)
    lat1 = numpy.radians(lat1)
    lat2 = numpy.radians(lat2)
    
    sdlon = numpy.sin(lon2 - lon1)
    cdlon = numpy.cos(lon2 - lon1)
    slat1 = numpy.sin(lat1)
    slat2 = numpy.sin(lat2)
    clat1 = numpy.cos(lat1)
    clat2 = numpy.cos(lat2)

    num1 = clat2 * sdlon
    num2 = clat1 * slat2 - slat1 * clat2 * cdlon
    denominator = slat1 * slat2 + clat1 * clat2 * cdlon

    return numpy.degrees(numpy.arctan2(numpy.hypot(num1, num2), denominator))