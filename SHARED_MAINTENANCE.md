# Shared UI maintenance

`shared_manifest.json` identifies the `mbct-shared-ui` release and expected SHA-256 hashes. Canonical sources live in the professional migration workspace under `shared_ui/`; the synchronization script copies them to the application repositories and regenerates their manifests.

## Rules

1. Make shared changes in the canonical source, not in one application's copy.
2. Review behavior in every application that receives the changed module.
3. Increment the shared release for a deliberate compatibility change.
4. Synchronize, regenerate manifests, and run all three repositories' tests.
5. Never weaken the integrity test to accept an unexplained difference.

Core receives common theme/dialog/path/build infrastructure. Viewer and Synthesis additionally receive the same visualization and map-tool modules. Application-specific numerical engines and entry points remain in their own repositories.
