# Codex Ops: coordination primitives

Small Python components for a local agent coordination system. They encode
bus envelopes, bound inbox payload capture, and classify already supplied
inbox headers, wake records, and helper inventory. These functions do not
discover host state, deliver messages, submit wakes, or launch helpers.

The caller supplies trusted identity and timing context. Message bodies are
untrusted data. Invalid inputs are not evidence that an operation is safe to
retry; an uncertain helper still needs independent reconciliation. This
extract does not include MCP or service registration or any host configuration.

With Python 3.10 or later:

```sh
python3 -m unittest -v
```

In plain English: the tests use fictional messages and records, with no
process launches or network calls. See [LICENSE](LICENSE).
