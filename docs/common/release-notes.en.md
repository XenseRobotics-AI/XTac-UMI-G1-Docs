# Documentation release notes {#release-notes}

Matching software and main changes for each documentation version. Changes to the software itself are in [Backpack Kit versions](../backpack/versions.md#history), [Developer Kit versions](../pc/versions.md#whats-new) and [SDK migration](../sdk/index.md#migrate).

## v0.1.4 (2026-11-30) {#v014}

Matching: Collector 0.5.0, XR 0.4.6, SDK 0.5.1 (firmware 1.3.1), collection v0.1.6.

- New: [XHE data format](../backpack/xhe-format.md) and [FAQ](../product/faq.md).
- Backpack Kit updated to Collector 0.5.0: XHE recording by default, 1080p wrist images, finalization checks, automatic upload; no rollback to 0.4.7. Instructions checked against 0.5.0, with export, upload and the V1 training MCAP format filled in.
- Gripper firmware requirement unified at 1.3.1 or later; Pico OS must be 5.15.8 or later and XTac UMI XR 0.4.6 or later.
- SDK 0.5.0 / 0.5.1 migration notes; Developer Kit visuotactile images no longer mirrored; the follower gripper chapter split into four pages.
- Pages checked against XHE spec 0.2: visuotactile images are the 700×400 rectified on the device, and XHE poses are recorded in the recording-time world frame; glossary adds XHE and V1; the live view documents left / right gripper colors.
- TacVerse figures updated; visuotactile rate (60Hz) and follower IMU corrected.

## v0.1.3 (2026-11-10) {#v013}

Matching: Collector 0.4.7, XR 0.3.9, SDK 0.4.6, collection v0.1.6.

- Backpack Kit updated to Collector 0.4.7: leader firmware ≥ 1.2.7 to record, recording stops on USB disconnect, low frame-rate warnings and raw MCAP download.

## v0.1.2 (2026-10-28) {#v012}

Matching: Collector 0.4.6, XR 0.3.6, SDK 0.4.5, collection v0.1.5.

- Backpack Kit updated to Collector 0.4.6: start pose check; exported poses relative to the headset at record start.
- SDK visuotactile examples added; gripper firmware moves to leader 1.2.7 / follower 1.2.17.

## v0.1.1 (2026-10-13) {#v011}

Matching: Collector 0.4.3, XR 0.3.3, SDK 0.4.3, collection v0.1.1.

- First-use host setup and from-scratch SDK installation added.
- Product name unified as XTac UMI; English screenshots on English pages; version menu in the header.

## v0.1.0 (2026-10-07) {#v010}

First release. Matching: Collector 0.4.3, XR 0.3.2, SDK 0.4.1, collection v0.1.0.
