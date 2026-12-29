# Layered architecture

API endpoints validate uploads and requests. Storage owns UUID-based local file lookup. Analysis functions are deterministic Pandas transformations. The optional LLM planner produces one structured tool call. The API rejects unknown operations and argument sets before dispatch; it never evaluates generated code. This keeps analytical behavior independently testable. Hosted deployments need authenticated dataset ownership, bounded storage, and provider/privacy review.
