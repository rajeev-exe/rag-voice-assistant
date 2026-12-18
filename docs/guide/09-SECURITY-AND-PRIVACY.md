# Security and privacy

Workspaces use a server-created HttpOnly capability cookie, temporary runtime files and separate conversation identifiers. Backend shutdown removes the active runtime. Crash cleanup and the runtime registry are implemented in Runtime; this is not secure erasure of disk blocks, encryption, authentication or production tenant isolation. Browser screenshots, developer exports and copied evaluation files need their own handling policy.

External text inference requires ALLOW_EXTERNAL_INFERENCE, provider authorization, credentials and GENERATION_FREE_VERIFIED. Recorded audio has additional flags. Browser recognition may use the browser vendor's service independently of backend flags: avoid it for confidential audio unless its privacy behavior is acceptable. A microphone permission is not proof of an offline STT path.

Evidence is untrusted. INSTRUCTION filtering and the generation system prompt reject common injection forms. Coverage and citation checks reduce risk; they do not prove immunity to prompt injection or hallucination. No secrets are inserted into model messages. Do not expose the loopback app on a public interface.

Before commercialization: authenticated identity, authorization testing, retention policy, encryption, auditing, abuse limits, deployment hardening and a dependency/model/data license review are required.

Learning questions: What evidence verifies this behavior? Which failure could invalidate the claim? What would change at commercial scale?
