The API server of this cluster does not record who does what. Change that.

1. Write the audit policy `/etc/kubernetes/audit/policy.yaml`:
   - All requests for Secrets and ConfigMaps are recorded at the level `Metadata`.
   - Requests that create or delete a Pod in the namespace `chancery` are recorded at the level `RequestResponse`.
   - Nothing else is recorded, and never the stage `RequestReceived`.
2. Let the API server use this policy and write the log to `/var/log/kubernetes/audit/audit.log`.
3. Old log files are kept for `7` days, but at most `2` of them. A file has at most `50` MB.

The API server must work again in the end.
