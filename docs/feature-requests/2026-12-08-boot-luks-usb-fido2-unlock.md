---
kind: issue
status: active
last_verified: 2026-12-08
---

# Boot LUKS unlock with USB keyfile first, any enrolled YubiKey second, and passphrase fallback

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-08
- **Request type:** Feature request
- **Request state:** Proposed
- **Priority:** Medium — Wave 2 after Lock Screen v1 (`intake:req-lock-screen-fido2-unlock`)
- **Requester / source:** Owner, intake interview
- **Read when:** designing, planning, implementing, or verifying LUKS boot unlock across `omarchy-main`, `omarchy-legion-laptop`, and `omarchy-asus-l203m`.
- **Search terms:** boot unlock, LUKS, initramfs, Plymouth, USB keyfile, FIDO2, YubiKey, M4, mkinitcpio, Limine
- **Relates to:** [Lock screen and boot unlock interview](../interviews/2026-12-08-lock-screen-and-boot-unlock.md), [Lock screen FIDO2 unlock request](2026-12-08-lock-screen-fido2-unlock.md)

## Summary

Add a predictable, multi-key LUKS boot unlock flow for `omarchy-main`, `omarchy-legion-laptop`, and `omarchy-asus-l203m`: try the enrolled USB keyfile first (10-second stage), then offer FIDO2 PIN + touch unlock with **any** of the three enrolled YubiKeys (`ntw-nfc-a`, `ntw-nano-a`, `ntw-nano-c`), while keeping the existing LUKS passphrase slot intact as an always-available fallback. Keep boot unlock completely independent of lock-screen PIN state.

## User Need / Problem

- **Who:** The owner booting `omarchy-main`, `omarchy-legion-laptop`, and `omarchy-asus-l203m`.
- **Current friction:** Both laptops have USB keyfile boot unlock, and `omarchy-main` has a USB keyfile enrolled (not yet reboot-tested), with no FIDO2 LUKS slots enrolled. The older Oct 9 M4 design predates the USB-first stage, and the Oct 25 draft only listed two YubiKeys (before `ntw-nano-a` / 0408 was enrolled on Nov 14) and left the "PIN once per boot" cross-boot coupling unresolved.
- **Desired outcome:** Normal unattended/home boots unlock automatically via the USB keyfile within 10 seconds; when the USB keyfile is absent, any of the three YubiKeys unlocks root LUKS with FIDO2 PIN + touch; and the existing LUKS passphrase always works as recovery.

## Proposed Behavior

1. **Three-stage boot unlock order (initramfs / Plymouth):**
   - **Stage 1 (USB keyfile, 10 s):** Probe the host's enrolled USB keyfile first so existing USB-keyfile unattended/home boots keep working unchanged.
   - **Stage 2 (FIDO2 YubiKey, PIN + touch):** If no USB keyfile unlocks within 10 s, allow unlocking with **any** of the three enrolled YubiKeys (`ntw-nfc-a`, `ntw-nano-a`, `ntw-nano-c`) using FIDO2 PIN + touch, following the M4 Rust/libfido2/libcryptsetup boot coordinator design (no Python or desktop shell dependency in initramfs).
   - **Stage 3 (LUKS passphrase fallback):** Keep the existing LUKS passphrase slot working at all times if no key is plugged in, PIN fails, or the user chooses passphrase.
2. **Independent from lock-screen PIN:**
   - Boot unlock and lock-screen unlock (`ntw.lock`) stay independent — no initramfs-to-userspace "PIN once per boot" state token.
3. **Prerequisite & rollout order:**
   - First, reboot-test `omarchy-main`'s existing USB keyfile boot image (owned by `machine-configuration-omarchy-main`) so the baseline is verified.
   - Next, pilot FIDO2 LUKS enrollment and boot unlock on one laptop first (`omarchy-legion-laptop` or `omarchy-asus-l203m`) before rolling out to the second laptop and `omarchy-main`.

## Acceptance Criteria

1. `boot:ac-main-usb-prereq` — `omarchy-main` passes a real reboot test with its existing USB keyfile boot image before any FIDO2 LUKS enrollment or initramfs change on main.
2. `boot:ac-usb-first-stage` — With the host's USB keyfile plugged in, boot unlocks automatically within the 10-second Stage 1 window without prompting for FIDO2 or passphrase.
3. `boot:ac-any-three-yubikeys` — Without the USB keyfile, each of the three enrolled YubiKeys (`ntw-nfc-a`, `ntw-nano-a`, `ntw-nano-c`) unlocks root LUKS with FIDO2 PIN + touch.
4. `boot:ac-passphrase-intact` — With neither USB keyfile nor YubiKey plugged in (or after cancelling FIDO2), the existing LUKS passphrase unlocks root normally; slot 0 and existing password/USB slots are untouched.
5. `boot:ac-laptop-pilot` — Full FIDO2 boot proof (including hibernation/Limine snapshot preservation and rollback check) passes on one laptop before enrolling or rebuilding `omarchy-main`.

## Non-goals

- "PIN once per boot" cross-boot state sharing between initramfs and `ntw.lock`.
- Headless `omarchy-basement` boot changes.
- Automatic enrollment, initramfs rebuilds, or unannounced reboots (every reboot requires explicit owner confirmation right before rebooting).

## Constraints / Compatibility

- **LUKS safety rules (mandatory):** no `rd.luks.*` kernel parameters; never wipe slot 0 or the password slot; never run `--wipe-slot=fido2`.
- Boot runtime cannot depend on Python, Wayland, or Quickshell (follows the M4 Rust design).
- Preserve Limine snapshots, hibernation, and existing USB keyfile slots.
- Repos involved: `omarchy-auth-prompts` (`boot/` coordinator & tooling), `machine-configuration-*` (per-host `mkinitcpio`, `crypttab`, Limine config, and host proof records).

## Evidence / Examples

- [Lock screen and boot unlock interview](../interviews/2026-12-08-lock-screen-and-boot-unlock.md)
- Reconciled prior drafts: `omarchy-auth-prompts:docs/specs/2026-10-09-m4-boot-unlock-design.md`, `omarchy-auth-prompts:docs/plans/2026-10-10-m4-boot-unlock.md`, `omarchy-auth-prompts:docs/plans/2026-10-25-screen-and-boot-unlock.md`, `omarchy-auth-prompts:plans/luks.md`

## Work graph

```yaml
- id: intake:req-boot-luks-usb-fido2-unlock
  kind: request
  links:
    originates_from:
      - intake:obs-boot-and-lock-intake
    blocked_by:
      - target: intake:req-lock-screen-fido2-unlock
        release_check: Lock Screen v1 has been delivered and meets its acceptance criteria.
```
