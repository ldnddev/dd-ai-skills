# Requirements note for dd_growth_pull.py

These packages belong in the operator environment that runs the pull.
Do not pip-install them from this skill, from an install hook, or from CI.

- `google-auth`
- `google-api-python-client`
- `google-analytics-data`
- `google-analytics-admin`

Credentials are not in this repo. Set `GOOGLE_APPLICATION_CREDENTIALS` (path
to the service-account JSON) in the environment. Optional: `AHREFS_API_TOKEN`
(skipped when unset; v0.1 does not call Ahrefs even when it is set).

See SKILL.md for the allowed scopes (`webmasters.readonly` and
`analytics.readonly`) and for the rule that keys are named only.
