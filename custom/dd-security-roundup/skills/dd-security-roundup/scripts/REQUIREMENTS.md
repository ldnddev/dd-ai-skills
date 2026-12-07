# Requirements note for the dd-security-roundup helper scripts

- Python 3.9 or newer (uses `zoneinfo`).
- Standard library only. There is nothing to pip-install, and nothing should be installed from this tree.
- No credentials. The scripts do not read environment variables for secrets, and do not accept keys, tokens or cookies.
- Network: GET only. The NVD, KEV and WordPress.org scripts use HTTPS to one named host each. `linkcheck.py` also fetches the http or https href and Markdown links found in the file it is given, except wpscan.com and its subdomains, which are skipped without a fetch (WPScan API terms: https://wpscan.com/api/). It refuses localhost, `.local` names, private and alternate IP literals (including on redirects), and URLs with userinfo (redacted in output). By default it resolves names and, if every answer is in 198.18.0.0/15 (this box's sinkhole), falls back to the literal check. `--strict-dns` forces a full DNS check. `--no-strict-dns` skips DNS; do not use that flag on Jared's machines.
- Every request has a timeout and a response size cap, and the scripts sleep between requests.
- Scripts take dates and paths as arguments. Nothing is hardcoded to a date or a machine path.
- Run the offline tests with `python3 -m unittest discover -s . -p 'test_roundup_scripts.py'` from the scripts folder.
