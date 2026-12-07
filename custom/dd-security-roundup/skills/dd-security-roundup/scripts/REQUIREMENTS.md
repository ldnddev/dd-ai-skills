# Requirements note for the dd-security-roundup helper scripts

- Python 3.9 or newer (uses `zoneinfo`).
- Standard library only. There is nothing to pip-install, and nothing should be installed from this tree.
- No credentials. The scripts do not read environment variables for secrets, and do not accept keys, tokens or cookies.
- Network: GET only. The NVD, KEV and WordPress.org scripts use HTTPS to one named host each. `linkcheck.py` also fetches the http or https URLs found in the file it is given, which refuses localhost and private, loopback and link-local IP literals.
- Every request has a timeout and a response size cap, and the scripts sleep between requests.
- Scripts take dates and paths as arguments. Nothing is hardcoded to a date or a machine path.
- Run the offline tests with `python3 -m unittest discover -s . -p 'test_roundup_scripts.py'` from the scripts folder.
