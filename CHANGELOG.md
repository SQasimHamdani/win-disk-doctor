# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.2.0] - 2026-12-03
### Added
- The pip and npm caches are measured where `PIP_CACHE_DIR` or `npm_config_cache` moves them. A
  moved cache is labelled "check first" because the folder may hold other files (#9).
- The summary suggests an administrator terminal when some files could not be read (#7).
- README screenshot made from made-up data (#11).

### Changed
- The text report starts with a total for each label (#5).

### Fixed
- A file where a folder is expected is no longer reported as "no access" (#3).
- README usage commands can be copied and run as written (#1).

## [0.1.0] - 2026-11-26
### Added
- Read-only report of eight Windows locations with size, label and plain-language explanation.
- Text and JSON output.
- Test suite and continuous integration on Windows.
