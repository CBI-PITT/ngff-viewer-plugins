# Registry signing keys

The index (`registry/registry.json`) is signed with an ed25519 key; the client compiles in the
trusted PUBLIC keys (`viewer-app::registry::TRUSTED_REGISTRY_KEYS`) and refuses an unsigned or
modified `https` index.

- **Private key**: held by the release manager, OUTSIDE this repo (currently
  `~/.config/ngff-viewer/registry-key`, 0600 on the dev machine). Never commit it, never paste it
  into an issue/CI log. Back it up offline.
- **Public key**: listed in `TRUSTED_REGISTRY_KEYS` and in the signature document
  (`registry/registry.json.sig` → `"key"`).
- **Generate**: `python3 scripts/sign_registry.py --genkey <path>` (prints the public key).
- **Sign after every index regeneration**:
  `python3 scripts/sign_registry.py --key <path> --index registry/registry.json`.
- **Rotation**: keep two keys in `TRUSTED_REGISTRY_KEYS` — the current signer and the next key —
  published one app release ahead of the switch. Removing a key requires an app release.

Current key (generated 2026-12-03):

```
b9fbd41db9264c206686630235a483784f71b355d0f19aa88502de78c464ced2
```
