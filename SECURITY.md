# Security policy

Report suspected vulnerabilities privately to the repository maintainers rather
than opening a public issue. Include affected components, reproduction steps, and
potential impact without including real credentials or customer data.

Use a secret manager in deployed environments. The application must run with a
read-only analytics database role for AI-generated SQL, application-owned FAISS
storage, restricted network access, and HTTPS at the ingress. Rotate any secret
that may have entered logs, source control, images, or build artifacts.
