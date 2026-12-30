# Security

This policy covers vulnerability reports for the current Subledger source
preview. Include the affected commit so maintainers can identify the code
under review.

Report suspected vulnerabilities privately. If GitHub private vulnerability
reporting is enabled for this repository, use
[Report a vulnerability](https://github.com/humzakhan/subledger/security/advisories/new).
If it is unavailable, use a private maintainer channel you already have.
If neither channel is available, withhold details while asking how to reach
a maintainer privately.

Include the operating system, installation method, impact and enough
information to understand the issue. Use synthetic
inputs. Keep client data, credentials, holdout rows, protected-store contents
and identifying paths out of the report and its attachments.

For ordinary setup issues and bug reports, follow [SUPPORT.md](SUPPORT.md).
See the [security and privacy design](docs/architecture/security-privacy.md) for
privacy classes, holdout protection and the isolation tiers.
