# Legacy barrier fallback (RX 580 / Polaris)

Branch `rx580-legacy-barriers-fallback`. Goal: let the layer start on GPUs
without D3D12 enhanced barriers (AMD Polaris, e.g. RX 580 2048SP: FL 12_0,
no `D3D12_OPTIONS12.EnhancedBarriersSupported`, no mesh shaders, no native
SV_Barycentrics), instead of aborting in `checked_device`.

## What was rewritten

- `crates/larp-gpu/src/barriers.rs`
  - Legacy mode flag (`set_legacy`/`legacy`), forced by
    `LARP_LEGACY_BARRIERS=1` or set automatically when the device lacks
    enhanced barriers.
  - `record()` — the single choke point for title barrier groups, layer
    waits and syncs — translates to legacy `ResourceBarrier`s in legacy
    mode: texture layout changes become state transitions
    (`layout_state`, inverse of `state_layout`), global barriers become a
    null-resource UAV barrier (orders all UAV accesses: stronger than the
    enhanced global barrier), same-state UAV entries become a UAV barrier
    on the resource, read-to-read entries are dropped.
  - `record_textures` and `clamp_after` (buffer barrier) get the same
    translation; `Barrier` (CommandList7) is never called in legacy mode.
- `crates/larp-gpu/src/host.rs`
  - `checked_device` no longer aborts when enhanced barriers are missing:
    it enables legacy mode and accepts SM < 6.6 devices. SM 6.6-only
    pipelines are refused where they are created (mesh pipelines already
    were).
  - `owned_title_buffer` creates a committed UAV buffer in COMMON instead
    of Device10 layout creation.
- `crates/larp-gpu/src/resource.rs`
  - Host textures are created committed in the nearest legacy state
    instead of Device10 layout creation; no castable-format list (casts
    fall back to copies), no alias-pool placement.

## Known losses / risks (honest list)

- Over-synchronization: legacy transitions and UAV barriers wait for more
  than enhanced barriers. Correctness first, performance second.
- Subresource ranges transition every subresource (flattened range math
  needs the texture shape, which the barrier does not carry). The debug
  layer may complain where subresources were in different states.
- Split barriers are recorded whole.
- Layouts without a legacy state map to the nearest state; UNDEFINED and
  the displayed layout map to COMMON.
- `ID3D12GraphicsCommandList7`/`ID3D12Device10` interface casts are still
  required to succeed (they do when the Agility SDK runtime,
  `D3D12Core.dll`, is present — interface availability is not the same as
  the enhanced-barriers feature). Without the SDK DLL the device check
  still fails earlier, as before.
- SV_Barycentrics: shaders that declare it (emitter:
  `crates/larp-shader/src/emit`) will still fail PSO creation on Polaris,
  which has no barycentrics support. A real fallback means computing
  barycentrics from derivatives in the emitter — not done here.
- Mesh shaders: already refused when the host lacks them
  (`pipeline/host.rs`); those draws are skipped, not emulated. The
  Victory/Old Wolf mesh-as-vertex emulation was not transplanted.
- SM 6.6 dynamic resources: pipelines using them will fail on SM 6.5
  Polaris drivers. Not rewritten.

## Verification status

- Unit test added for `layout_state` round-trip
  (`legacy_layout_state_round_trip`).
- NOT compiled or run on hardware in the environment where this was
  written (no Rust toolchain / Windows target there). The Windows CI
  (`check.yml` on the PR) is the first real compile signal, and an
  RX 580 + Xeon test by Mateus is the first real runtime signal.
  Do not claim this runs the game until both happen.
