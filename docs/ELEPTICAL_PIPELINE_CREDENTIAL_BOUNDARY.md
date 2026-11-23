# Eleptical knowledge pipeline: credential boundary

The Eleptical Execute workflow samples a bounded set of public GitHub repositories and collects documentation for retrieval. Public repository content is untrusted input and must not receive a write-capable repository token.

## Token handling

- The \`tests\` job is read-only.
- The \`collect\` job keeps its existing release-write permission because the final step updates the private \`eleptical-knowledge-latest\` release.
- Both jobs pin \`actions/checkout\` v7.0.1 and \`actions/setup-python\` v7.1.0 to immutable upstream commit SHAs. These releases use Node 24 rather than the deprecated Node 20 runtime.
- Both checkout steps set \`persist-credentials: false\`; the checkout token is not left in local Git configuration.
- The discovery and documentation-collection scripts receive no \`GITHUB_TOKEN\` or \`GH_TOKEN\` environment variable. They only read bounded public metadata and documentation.
- The release-upload step is the only step that receives \`GH_TOKEN\` from \`secrets.GITHUB_TOKEN\`.
- Do not add a token to the discovery or collection steps. If authenticated API access becomes necessary, redesign the permission boundary first rather than forwarding the release token.

## Request bounds and rate limits

The workflow validates at most 8 topic names and 5 repositories. Discovery spaces topic searches by 1.1 seconds; repository collection performs bounded metadata/tree requests and the collector enforces file and byte limits. Unauthenticated GitHub API rate limits are therefore expected to be sufficient for the default run. A rate-limit response should fail visibly; do not silently switch to a write-capable token.

## Cost and data boundary

This workflow performs documentation retrieval and builds a local SQLite index; it does not call an AI provider, download model weights, or train a model. The private GitHub Release remains the durable snapshot. No Actions artifact transfer is introduced, avoiding extra artifact-storage usage.

Treat collected text as untrusted: review license, attribution, privacy, factual quality, and prompt-injection risks before reuse or fine-tuning.
