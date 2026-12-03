# ngff-viewer plugin registry

The official plugin index for the [ngff-viewer](https://github.com/CBI-PITT/web3d_rust).
Public so labs outside CBI-PITT can install reviewed plugins.

This repository holds **data only**: the signed index, the per-plugin metadata, and the
policy. Plugin artifacts are GitHub release assets here (or, for third parties, on their own
hosting), pinned by sha256 in the index.

```
registry.json        the index (schema 1) — GENERATED, never hand-edited hashes
registry.json.sig    its detached ed25519 signature (the client requires one for https)
schema.json          the index JSON Schema
POLICY.md            what `verified` means, namespaces, yanking, the review bar
plugins/<id>.json    per-plugin reviewed metadata (the SOURCE of truth for an entry)
keys/                the signing key's public half + handling notes
validate.py          the CI check (schema shape + signature)
```

## Install

In the app: **Plugins… → Registry → Refresh**, pick a plugin, review the permission sheet,
Install. Or set `[plugins] registry = "https://raw.githubusercontent.com/CBI-PITT/ngff-viewer-plugins/master/registry.json"`
(the default) in `config.toml`.

The client verifies the index signature and every artifact's sha256 before anything is
written, preflights the wasm sandbox (ABI + descriptor), and records what was granted.

## Publishing a first-party plugin (maintainer)

Run from a checkout of the app repository (the build pipeline lives there):

```bash
# build the artifact (see the app's AGENTS.md for the wasm env)
cargo build --release -p computational-clearing-wasm --target wasm32-unknown-unknown
cp target/wasm32-unknown-unknown/release/computational_clearing_wasm.wasm /tmp/plugin.wasm

# publish the artifact as a release in THIS repo (flat tag: slashed tags 404)
gh release create "plugin-computational-clearing-wasm-0.1.0" /tmp/plugin.wasm \
  --repo CBI-PITT/ngff-viewer-plugins --title "computational-clearing-wasm 0.1.0" --notes "…"

# regenerate the index from plugins/ + the built bytes, then sign it
python3 scripts/gen_registry.py \
  --plugins <this-repo>/plugins \
  --artifact computational-clearing-wasm=/tmp/plugin.wasm \
  --repo CBI-PITT/ngff-viewer-plugins --out <this-repo>/registry.json
python3 scripts/sign_registry.py --key ~/.config/ngff-viewer/registry-key \
  --index <this-repo>/registry.json

# commit registry.json + registry.json.sig (CI validates the signature)
```

The private signing key stays with the release manager, **outside** any repository. See
`keys/README.md` for rotation and backup.

## Adding a third-party plugin

1. Build a sandboxed wasm plugin against the published plugin ABI; the descriptor's `id`,
   `version` and `kind` must match your entry. The artifact must be fetchable over HTTPS and
   immutable per version (a re-upload requires a new version).
2. Open a PR adding `plugins/<your-namespaced-id>.json` (id, name, kind, version, abi,
   min_app, description, author, license, homepage, changelog, verified:false, capabilities,
   tag/asset or a full artifact URL) and link the source at the exact tag.
3. CI checks the schema shape. A maintainer reviews the source and the artifact bytes, pins
   the sha256, sets `verified: true`, regenerates + signs the index. Every new version is a
   new PR — we never auto-follow a publisher's releases.
4. Yanking hides a version from new installs and warns existing users; it never uninstalls.

Read `POLICY.md` first — especially the capability classes (`io:read`, `io:read:siblings`,
`net:https`, `net:lan`) and what "can send data to the hosts it contacts" means.
