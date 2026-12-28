# Security

## Reporting a vulnerability

Report privately through GitHub: open the repository's **Security** tab,
choose **Report a vulnerability**, and fill in the private security advisory
form. Please do not open a public issue for a vulnerability.

Expect an acknowledgement within a week. This is a student research project
with no on-call rotation, so a fix may take longer than that.

## Scope

This repository is a batch analysis toolkit. It runs locally, serves no
network traffic, stores no credentials, and reads no secrets. There is no
deployed instance to attack.

The realistic risk is in what it parses. The CSV parser and the report tooling
read files you point them at, so treat an untrusted CSV, `.docx` or `.xlsx`
the way you would treat any untrusted input to a local tool. Findings worth
reporting include a crash, a hang or arbitrary file write triggered by a
crafted input file, and anything in the GitHub Actions workflow that would let
untrusted pull request content run with write access.
