# Release guide — MBCT Core 1.2.1

1. Review `CHANGELOG.md`, `CITATION.cff`, version constants, requirements, and licence.
2. Run the complete test and compilation commands in `VALIDATION.md` from a clean copy.
3. Complete target-platform builds and packaged smoke tests in `BUILD.md`.
4. Verify no generated outputs, caches, secrets, user maps, or large third-party resources are tracked.
5. Verify shared-file integrity against `shared_manifest.json`.
6. Create the independent GitHub repository `bklugah/MBCT-Core` only through an authorized publication step.
7. Push the reviewed source, create the version tag, and attach platform artifacts plus SHA-256 files.
8. Archive the exact release and add its DOI to citation metadata only after archival.

The local source package is not evidence that the GitHub repository, release tag, DOI, or executable exists.
