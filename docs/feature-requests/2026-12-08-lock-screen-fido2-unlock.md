---
kind: issue
status: active
last_verified: 2026-12-08
---

# Lock screen unlock with security key, fingerprint, or password (`ntw.lock`)

## Agent Index

- **Kind:** issue
- **Status:** active
- **Level:** I1
- **Last verified:** 2026-12-08
- **Request type:** Feature request
- **Request state:** Accepted (2026-12-09)
- **Priority:** High — first delivery track before Boot Unlock (LUKS)
- **Requester / source:** Owner, intake interview
- **Read when:** designing, planning, implementing, or verifying the `ntw.lock` shell plugin and `/etc/pam.d/omarchy-lock-fido2` PAM service.
- **Search terms:** lock screen, ntw.lock, omarchy.lock, FIDO2, YubiKey, fingerprint, password fallback, auth-turn, auth-cards, PamContext
- **Relates to:** [Lock screen and boot unlock interview](../interviews/2026-12-08-lock-screen-and-boot-unlock.md)

## Summary

Replace Omarchy 4.6's built-in `omarchy.lock` plugin with `ntw.lock` (following the `ntw.polkit` pattern) so the desktop lock screen supports YubiKey/FIDO2 unlock (switchable touch-only or PIN + touch), keeps Omarchy 4.6's parallel fingerprint flow on laptops, keeps password unlock always independent and available, matches the shared `auth-cards` visual style, and participates in the `auth-turn` hardware queue.

## User Need / Problem

- **Who:** The owner unlocking `omarchy-main`, `omarchy-legion-laptop`, and `omarchy-asus-l203m`.
- **Current friction:** Polkit, SSH, and remote approval all use YubiKey/FIDO2 with the shared `auth-cards` look and `auth-turn` queue, while the lock screen only supports password and fingerprint (`omarchy.lock`). Earlier lock-screen experiments also showed that an unqueued lock-screen touch can collide with or approve a hidden polkit request.
- **Desired outcome:** Locking and unlocking any of the three desktops works seamlessly with a YubiKey (touch or PIN + touch), fingerprint (where available), or password, in the same card style as `ntw.polkit` and `ntw.ssh-askpass`, without ever risking lockout or device contention.

## Proposed Behavior

1. **Plugin & PAM split (`omarchy-auth-prompts` + `auth-cards`):**
   - Ship `ntw.lock` as a `keepLoaded` Quickshell service plugin (bundling `AuthUi` from `auth-cards` at release time) that replaces `omarchy.lock`.
   - Install one dedicated root PAM service `/etc/pam.d/omarchy-lock-fido2` (`pam_u2f.so` with `cue`, `authfile=/etc/fido2/fido2`, and optional `pinverification=1`) through `install.py --system`. Leave `/etc/pam.d/omarchy-lock-password`, `/etc/pam.d/omarchy-lock-fingerprint`, and `/etc/pam.d/sudo` untouched.
2. **Method defaults & fallback:**
   - Configurable default method (`security-key` default; `password` supported via `shell.toml`).
   - On a fresh lock with `security-key` default: if sysfs reports ≥ 1 FIDO key plugged in, select Security key and arm one bounded attempt once visible, awake, and holding an `auth-turn`. If 0 FIDO keys are plugged in, focus Password immediately so the user can type without switching; plugging a key in later enables `Ctrl+K` without clobbering partly typed password input.
3. **Keyboard controls (Omarchy convention, `Super` unbound):**
   - `Tab` / `Shift+Tab` and arrow keys navigate the method selector; `Ctrl+K` switches to Security key, `Ctrl+P` switches to Password, `Enter` submits/activates, `Escape` cancels the active key attempt without unlocking and suppresses automatic re-arming until explicit selection or a new lock lifecycle.
   - Switching to Password cancels any active FIDO attempt immediately and focuses the password field without waiting on hardware cleanup.
4. **PIN policy & lockout protection:**
   - Switchable touch-only vs PIN + touch (same toggle mechanism as `auth-prompts-apply --pin`).
   - In PIN mode, display remaining tries (`Only N PIN tries left`, matching `ntw.ssh-askpass`) and keep Password always 1 shortcut away so wrong PINs never lock the user out or brick the YubiKey PIN shared with SSH.
5. **Parallel fingerprint support:**
   - On machines with a fingerprint reader (`omarchy-legion-laptop`), keep Omarchy 4.6's `omarchy-lock-fingerprint` `PamContext` running in parallel with its existing sleep/blank pause and retry backoff, and surface fingerprint status cleanly in the lock card.
6. **Turn queue & remote-approval compatibility:**
   - `ntw.lock` takes an `auth-turn` before touching the FIDO device and cancels/releases hardware cleanly on `Ctrl+P`, `Escape`, display blank, suspend, unlock, or lock-surface loss.
   - Hold the Wayland session lock (`WlSessionLockSurface`) through failures, method switches, cancelled attempts, and `remote-approval`'s locked-seat polkit hold (`10f1a23`).
7. **Rollout order:**
   - Pilot live on one laptop first (`omarchy-legion-laptop`, exercising FIDO2 + fingerprint + password together), then roll out to `omarchy-asus-l203m` and `omarchy-main`.

## Acceptance Criteria

1. `lock:ac-fido2-touch-and-pin` — On a locked desktop with a registered YubiKey plugged in, `ntw.lock` unlocks via touch (when PIN is off) and via PIN + touch (when PIN is on), showing the `auth-cards` style and `Only N PIN tries left` on wrong PIN.
2. `lock:ac-no-key-password-fallback` — When 0 FIDO keys are plugged in on lock, Password is focused immediately and unlocks normally; plugging a key in while typing never clears or interrupts the password field.
3. `lock:ac-shortcuts-no-super` — `Ctrl+P` switches immediately from an active key wait to Password, `Ctrl+K` switches to Security key, `Tab`/arrows navigate controls, `Escape` cancels without unlocking, and `Super` remains unbound.
4. `lock:ac-fingerprint-parallel` — On `omarchy-legion-laptop`, fingerprint unlock continues to work in parallel alongside Security key and Password, with sleep/blank pause preserved.
5. `lock:ac-turn-queue-and-isolation` — `ntw.lock` takes and releases an `auth-turn` cleanly on cancel/sleep/unlock; a lock-screen touch cannot approve a hidden polkit or SSH request, and `remote-approval` locked-seat approval continues to hold without unlocking the screen.
6. `lock:ac-laptop-pilot` — Live pilot passes on `omarchy-legion-laptop` before deploying to `omarchy-asus-l203m` and `omarchy-main`; `/etc/pam.d/omarchy-lock-password` and `/etc/pam.d/sudo` remain unchanged.

## Non-goals

- LUKS boot unlock (tracked separately as Boot Unlock v2).
- "PIN once per boot" cross-boot state sharing between disk unlock and lock screen (deferred to Boot Unlock v2).
- Headless `omarchy-basement` (no desktop lock screen).

## Constraints / Compatibility

- Runtime Python remains `/usr/bin/python3` stdlib only.
- Hardware presence checks use sysfs only; no libfido2 probes overlap PAM, polkit, or SSH.
- All three enrolled YubiKeys (`ntw-nfc-a`, `ntw-nano-a`, `ntw-nano-c`) must work via `/etc/fido2/fido2`.
- Repos involved: `omarchy-auth-prompts` (plugin, companion/turn integration, `install.py --system` PAM installer), `auth-cards` (shared card props if needed), `machine-configuration-*` (host rollout checks / `update-rollout`).

## Evidence / Examples

- [Lock screen and boot unlock interview](../interviews/2026-12-08-lock-screen-and-boot-unlock.md)
- Existing request & draft: `omarchy-auth-prompts:plans/lock-screen.md`, `omarchy-auth-prompts:docs/plans/2026-10-25-screen-and-boot-unlock.md`
- Omarchy 4.6 built-in lock plugin inspected 2026-12-07: `/usr/share/omarchy/shell/plugins/lock/Service.qml`

## Work graph

```yaml
- id: intake:req-lock-screen-fido2-unlock
  kind: feature_request
  state: accepted
  links:
    originates_from:
      - intake:obs-lock-screen-first
      - intake:obs-lock-fingerprint
```
