# Security policy

## Supported versions

The only current release line is `0.1.x` (early draft; not production-certified).

## Reporting a vulnerability

**Do not open a public GitHub issue containing secrets, live case information, or exploit details.**
Once published, use the repository's private GitHub vulnerability reporting feature if enabled,
or contact maintainers privately using a contact channel they publish in the repository settings.
No public security email address is asserted by this template.

A useful report contains affected version, impacted component, reproducible fictional inputs,
and potential mitigation. Please do not test against third-party systems without authorization.

## Threat model boundary

4n6Schema specifies data formats. It does not authenticate writers, authorize access,
provide encryption, prove source authenticity, guarantee audit immutability, or secure storage.
Implementers are responsible for these controls. See `docs/security-and-privacy.md`.
