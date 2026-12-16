# Security policy

## Supported versions

Only the latest release receives fixes.

## Reporting a vulnerability

Please **do not** open a public issue for a security problem. Use GitHub's private reporting:
[Report a vulnerability](https://github.com/Arisudan/sweepsar/security/advisories/new).

Include what you found, how to reproduce it, and the impact. You should get a first response
within a few days. This is a volunteer project, so there is no guaranteed fix time.

## Scope notes

- sweepsar reads local GeoJSON and KML files. KML is parsed with Python's standard XML parser,
  so only open files you trust.
- sweepsar never talks to a vehicle. A flawed plan that could cause unsafe flight (for example
  wrong coordinates, altitude or distance maths) is treated as a high-priority bug: please report
  it the same way.
