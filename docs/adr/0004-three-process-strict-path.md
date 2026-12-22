# Run strict work through client, supervisor and server only

Replace the signed App Sandbox child, its per-job OS identity and the grant-spending gateway hop with a caller-side client, a supervisor on a kernel-authenticated Unix socket and a private server listener. The child held nothing worth stealing and ran with less privilege than its caller, while the decisive guarantees already live in the server and scheduler. Isolation instead rests on a dedicated service account for the supervisor and server; a host without one is a single principal and makes no isolation claim.
