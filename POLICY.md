# Registry policy

The registry is a curated list. This file states the bar; the index itself is generated from
`registry/plugins/<id>.json` (see `README.md`). The app's client enforces the mechanical rules
(schema, ABIs, 64-hex sha256, https URLs, id collisions); everything below is review policy.

## Install model

- **Explicit only.** The app fetches the index (cached), shows entries, and installs only on a
  click or an explicit harness command. There is no auto-update and no push channel.
- **Hash pinning always.** The index pins each artifact's sha256 (+size). The client refuses a
  mismatch by name and writes nothing.
- **Sandbox.** Wasm plugins run in the app's wasm host: no file/network access, a memory cap,
  a fuel budget. The sandbox is defense-in-depth, not an endorsement — a plugin can still be
  wrong, slow, or useless.

## `verified`

`verified: true` means **the source was reviewed and the artifact's hash is pinned in this
index**. It is not a security guarantee and not a support commitment.

- **First-party** entries (built from this repo by the release pipeline) are verified by
  construction.
- **Third-party** entries are verified after a maintainer review of the source and the
  artifact bytes, per version. The entry must carry the real publisher, license, homepage and
  changelog. Re-review is required for every new version; do not auto-follow a publisher's
  releases.
- An unverified entry may be listed only if the app labels it clearly ("third-party"); when in
  doubt, do not list it.

## Namespacing

- Third-party ids must be namespaced (`org.plugin`, e.g. `cbi.some-reader`). The publisher name
  in the id is the identity the review verifies.
- Ids are permanent. Transfers/abandonment are decided by the maintainers; a transferred id
  must not silently change behavior.
- Collisions with the app's built-in readers or with a compiled-in plugin are refused at
  install (the existing catalog rule).

## Artifacts

- Artifacts are immutable per published version. A re-upload that changes bytes requires a new
  version (the hash in the index would otherwise not match).
- First-party artifacts are committed under `artifacts/<id>/<version>/` in this repo and
  served from raw.githubusercontent (release assets are the alternative). Never overwrite a
  published version's bytes — a new version gets a new directory.
- Third-party artifacts may be hosted anywhere reachable over HTTPS, provided the index pins
  the exact bytes. Do not link an artifact behind an authentication wall or a redirect chain
  that can change.
- Only the `wasm` transport is installed by the registry client. The `source` (Python/uv) form
  is a labelled listing: out-of-process and **unsandboxed** — it must say so, must never be
  marked "recommended", and is never federated to a non-official source.

## Yanking and revocation

- `yanked: true` hides a version from new installs; installed users see a warning. Yanking
  never uninstalls anything.
- A compromised artifact is yanked **and** the index is regenerated without it. The client
  verifies hashes, so a yanked entry cannot be installed by version pinning either.
- The index is signed with ed25519 (a detached `registry.json.sig`; the client compiles in the
  trusted key list and refuses an unsigned/modified https index). The private key stays with the
  release manager, offline — it is never committed. Rotate by publishing the next public key in
  the compiled-in list a release before switching the signer.

## Adding a plugin (third party)

1. Build a sandboxed wasm plugin against the published ABI (`plugin-abi`, `ABI_VERSION = 1`);
   the descriptor's `id`, `version`, and `kind` must match the entry exactly.
2. Open a PR adding `registry/plugins/<your-id>.json` with the metadata and the release asset
   URL, plus a link to the source at the exact tag.
3. CI validates the schema; a maintainer rebuilds or re-hashes the artifact and reviews the
   source. On merge, the index is regenerated and the entry is live.
4. To ship a new version: another PR (new version + new hash). Never silent.

## Reporting

Open an issue tagged `security` for a malicious or broken entry. Maintainers can yank it
without an app release; the hash pin makes the removal effective immediately.
