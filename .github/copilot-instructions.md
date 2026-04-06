# Project Guidelines

## PowerShell Command Safety
- Write PowerShell commands in clear, readable, and reviewable form.
- Do not use obfuscation, encoding, or hidden execution techniques.
- Avoid Base64-encoded commands unless explicitly required and security-approved.
- Avoid dynamically constructed command strings and excessive string concatenation that conceals intent.
- Avoid alias-based concealment when a clear cmdlet form is available.
- Do not use hidden-window execution patterns.
- Do not use execution policy bypasses unless explicitly required and security-approved.
- Do not use reflection-based execution unless explicitly required and security-approved.
- Avoid behaviors that could resemble malicious activity.

## Reviewability Standard
- Prefer explicit cmdlets, named parameters, and straightforward pipelines.
- Optimize for commands that another engineer can audit quickly and safely.
