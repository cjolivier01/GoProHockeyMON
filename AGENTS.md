# Repository Agent Instructions

- Do not open GitHub pull requests as draft. Create ready-for-review PRs unless the user explicitly asks for a draft PR.
- Do not use the word `Codex` or refer to any AI agent in pull request titles, descriptions, comments, review requests, or branch names.
- For AMOLED side-screen navigation, use the raw-touch side-page overlay pattern in `src/amoled/parts/display_input_preview.inc`: keep LVGL tile scrolling disabled, track horizontal drag state from `readTouch`, move the off-screen `lv_obj_t` panel with `lv_obj_set_pos` as the finger moves, and snap it open/closed with `lv_anim_t` on release. This has tested as responsive, follows the finger, and remains easy to animate.

## Project Handoff Notes

- Current hardware target is a single ESP32-S3 1.8-inch AMOLED remote. Do not reintroduce ESP32-P4/Pi/P4 wiring assumptions unless the user explicitly changes hardware again.
- The snapshot preview path intentionally uses a still JPEG workflow: take one temporary GoPro photo only when not recording, download/display the JPEG preview, restore the exact camera preset saved before the snapshot (including custom video profiles), and delete the camera media file.
- The preview image is rendered through an LVGL canvas object inside the preview box. Avoid reverting this to direct `gfx->draw...` panel writes or timing-based redraw loops; those caused fullscreen/main-screen flicker and gray/black repaint bugs.
- The lower/action side button is exposed through both the GPIO expander and PMU power-key IRQ. Keep duplicate suppression in mind when changing single/double/long-click behavior.
- Avoid adding transient on-screen diagnostic text such as `Connect pressed` or `Action p...`; serial logs are acceptable for diagnostics, but the UI should stay user-facing.
- For UI issues and hangs, prefer reproducing with serial-injected UI events before asking for repeated manual testing. Use the firmware's serial commands such as `touch X Y [hold_ms]`, `swipe X1 Y1 X2 Y2 [duration_ms]`, `page ...`, `status`, and targeted test hooks to drive the same LVGL/touch paths, then verify the board still answers serial `status` after the interaction.
- Before new work after a merged PR, sync from `master` first so changes start from the merged state.
- Preserve the Mission 1 field case internal width, height, and depth across incremental revisions. Do not change any of those three dimensions without explicit user approval; keep latch, handle, mount, and insert refinements compatible with already-printed case parts whenever possible.
- Keep the Hockeymom configuration dimension guide synchronized: after changing `models3d/hockeymon-camera-case/hockeymom_cam_case_blender.py`, `models3d/mission1-dummy/gopro_mission1_dummy_blender.py`, or `models3d/hockeymon-camera-case/generate_hockeymom_cam_case_dimension_pdf.py`, run `make -C models3d dim-pdf` followed by `make -C models3d check-dim-pdf-sync`. Do not leave the local generated PDF stale even though `*.pdf` is Git-ignored.
- Keep generated print projects synchronized with model changes: update the 3MF generation whenever geometry, part selection, placement, or material assignments change; regenerate and validate the complete affected 3MF and STL exports, and refresh its plate overview before opening or updating a PR. Do not leave local generated artifacts stale even when Git-ignored.

## Task, worktree, and PR workflow

- Start each task in a sibling Git worktree based on freshly fetched `origin/master`, never under the repository root. If already in a task worktree, continue there. Leave the primary checkout unmodified. Remove task worktrees after their branches merge and prune stale entries.
- After implementation and validation, commit and open or update a ready-for-review PR without waiting for another request. Apply this to each repository changed. Leave PRs open; merge only when requested. Explicit instructions to keep work local or skip PRs/reviews override this default.
- Include the problem, resulting behavior, validation commands/results and material limitations. Use imperative, scoped commit messages. Do not include AI attribution in commits or anywhere a PR is visible.
- Always show full PR URLs, including progress updates and handoffs. Label companion links `Related PR:` or `Companion PR:`; never use closing directives for companion PRs. Check titles, descriptions and merge messages for accidental closing directives.
- After opening the PR, run two independent reviewers in parallel using the same model as the implementing agent, with maximum reasoning effort. Review the current PR revision. Fix actionable findings, validate again, and run another pair of reviews. Repeat until neither reviewer finds necessary fixes; non-blocking suggestions may remain. Summarize each round's findings, fixes and remaining risks in the PR or handoff without AI attribution.
- Run the applicable checks before opening the PR and before and after each review round. If review tools are unavailable or repeatedly stall, record that limitation and completed validation rather than blocking indefinitely. Dependency-pin-only updates still require validation but do not require another review cycle.
