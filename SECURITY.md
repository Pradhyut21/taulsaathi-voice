# Local prototype

The default deployment is a single-user development prototype. Run it on a trusted host and avoid exposing port 3000 to an untrusted network. Public hosting would need tenant isolation, authentication, request quotas and a deployment review. No app inputs request personal or payment data.

Audio is capped at 5 MB and decoded for up to 16 seconds using an FFmpeg subprocess restricted to pipes. The application keeps no raw-audio artifacts. The multipart parser may briefly spool a large upload to an operating-system temporary file and the handler closes uploaded files. Recognition, synthesis and the optional grammar check run locally. Only a local-service browser voice is considered if server speech output is missing. Transcripts are transient unless retention is enabled. Deleting local transactions clears the SQLite records and their revisions.

SQLite writes wrap the state and receipt checks in one transaction. Receipt hashes identify content changes and do not attest to who spoke or whether payment happened. Keep your own copies of exported receipts. Report implementation issues through the repository's issue process without including raw audio, transcripts or customer information.
