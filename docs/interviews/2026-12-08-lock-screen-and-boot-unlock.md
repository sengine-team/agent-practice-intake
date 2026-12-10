---
kind: issue
status: active
last_verified: 2026-12-08
---

# Lock screen and boot unlock: intake interview

## Agent Index

- **Kind:** issue
- **Status:** active
- **Request type:** Interview
- **Interview state:** Completed — Lock Screen v1 (`intake:req-lock-screen-fido2-unlock`) and Boot Unlock v1 (`intake:req-boot-luks-usb-fido2-unlock`) filed as Proposed requests
- **Scope:** `omarchy-auth-prompts`, `auth-cards`, and `machine-configuration-*` (cross-repo; parent requests live here)
- **Next step:** Design [Lock Screen v1](../feature-requests/2026-12-08-lock-screen-fido2-unlock.md), accepted on 2026-12-09. [Boot Unlock v1](../feature-requests/2026-12-08-boot-luks-usb-fido2-unlock.md) remains proposed for Wave 2.
- **Session:** Antigravity session in `/mnt/work/projects/omarchy-auth-prompts` (2026-12-08)
- **Read when:** scoping, prioritizing, or grooming lock-screen FIDO2 unlock or LUKS boot unlock work across the auth and machine-configuration repos.
- **Search terms:** lock screen, ntw.lock, omarchy.lock, boot unlock, LUKS, FIDO2, YubiKey, PIN policy, auth-cards, PamContext

## Coverage

Intake for two connected authentication tracks:

1. **Lock screen unlock (first):** adding YubiKey/FIDO2 unlock (touch or PIN + touch) with always-available password fallback to the Omarchy 4.6 lock screen (`ntw.lock` plugin replacing `omarchy.lock`, using the shared `auth-cards` look, `auth-turn` queue participation, and a dedicated `/etc/pam.d/omarchy-lock-fido2` PAM service).
2. **Boot unlock (second):** USB-first and/or YubiKey LUKS disk unlock in initramfs/Plymouth (reconciling the Oct 9 M4 design and Oct 25 draft).

Existing drafts referenced:
- `/mnt/work/projects/omarchy-auth-prompts/plans/lock-screen.md`
- `/mnt/work/projects/omarchy-auth-prompts/docs/plans/2026-10-25-screen-and-boot-unlock.md`
- `/mnt/work/projects/omarchy-auth-prompts/docs/specs/2026-10-09-m4-boot-unlock-design.md`
- `/mnt/work/projects/omarchy-auth-prompts/plans/luks.md`

## Wants

1. "then we need to start work on properly intake planning out the book [boot] and lock screen work" — structured intake and backlog for both lock screen and boot unlock.
2. "yes, lock screen first" — deliver Lock Screen v1 first as its own track before opening Boot Unlock (LUKS).
3. From existing lock-screen request (`plans/lock-screen.md`): unlock the Omarchy lock screen with a YubiKey touch or touch + PIN (configurable), with password always available, matching the `ntw.polkit` / `ntw.ssh-askpass` card look and participating in the `auth-turn` queue so a lock-screen touch never approves a hidden polkit/SSH request.
4. Scope for Lock Screen v1 (owner confirmed 2026-12-08): all three desktops (`omarchy-main`, `omarchy-legion-laptop`, `omarchy-asus-l203m`), piloting live on one laptop first before `omarchy-main`.
5. PIN policy for Lock Screen v1 (owner confirmed 2026-12-08): switchable touch-only vs PIN+touch (like `auth-prompts-apply --pin`); defer "PIN once per boot" to Boot Unlock v2.
6. Default method & shortcuts (owner confirmed 2026-12-08): Security key default (configurable to password-first); switch with `Tab`/arrows or `Ctrl+K` / `Ctrl+P`; `Super` stays unbound.
7. "can we work in fingerprint too" (owner 2026-12-08) — keep Omarchy 4.6's parallel `omarchy-lock-fingerprint` flow on machines with a fingerprint reader and surface it cleanly in `ntw.lock`.

## Open questions

### Needs owner decision (`human_decides`)

- `intake:q-lock-v1-no-key-behavior`: Answered 2026-12-08 — auto-focus Password immediately when 0 FIDO keys are plugged in, and never clobber typed input if a key is plugged in later. Filed in [Lock screen FIDO2 unlock request](../feature-requests/2026-12-08-lock-screen-fido2-unlock.md).
- `intake:q-boot-intake-timing`: Answered 2026-12-08 — Lock Screen v1 filed; capturing Boot Unlock (LUKS) requirements next.
- `intake:q-boot-precedence-keys`: Answered 2026-12-08 — USB keyfile first (10 s) → any of the 3 enrolled YubiKeys (`ntw-nfc-a`, `ntw-nano-a`, `ntw-nano-c`) → LUKS passphrase fallback.
- `intake:q-boot-pin-once`: Answered 2026-12-08 — require FIDO2 PIN + touch at boot, and keep boot PIN independent of lock-screen PIN (no cross-boot state token).
- `intake:q-boot-scope-rollout`: Answered 2026-12-08 — all three desktops (`omarchy-main`, `omarchy-legion-laptop`, `omarchy-asus-l203m`); reboot-test `omarchy-main`'s existing USB boot image first, then pilot FIDO2 LUKS on one laptop before main. Filed in [Boot LUKS USB + FIDO2 unlock request](../feature-requests/2026-12-08-boot-luks-usb-fido2-unlock.md).

### Reversible assumptions (`assume_pending_override`)

- `intake:q-lock-v1-plugin-shape`: Implement Lock Screen v1 as `ntw.lock` (a user plugin replacing `omarchy.lock`, bundling `AuthUi` from `auth-cards`) plus one root PAM file `/etc/pam.d/omarchy-lock-fido2` installed by `install.py --system`, leaving `/etc/pam.d/omarchy-lock-password` and `/etc/pam.d/sudo` untouched.
- `intake:q-lock-v1-pilot-host`: Pilot live on `omarchy-legion-laptop` first (since it also has a fingerprint reader, exercising all three methods — FIDO2, fingerprint, and password — on one machine before `omarchy-asus-l203m` and `omarchy-main`).

## Related interviews

- None yet.

## Work graph

```yaml
- id: intake:obs-boot-and-lock-intake
  kind: observation
  links: {}
- id: intake:obs-lock-screen-first
  kind: observation
  links: {}
- id: intake:obs-lock-fingerprint
  kind: observation
  links: {}
- id: intake:q-lock-v1-machines
  kind: question
  question:
    prompt: Which desktop machines are in scope for Lock Screen v1?
    route: human_decides
    status: answered
    answer: All three desktops (main, Legion, Asus), piloting live on one laptop first before main.
    affects: [intake:req-lock-screen-fido2-unlock]
    answered_by: human
    evidence: Owner confirmed the scope and laptop pilot in Wants item 4 and the interview log.
  links:
    originates_from: [intake:obs-lock-screen-first]
- id: intake:q-lock-v1-pin-policy
  kind: question
  question:
    prompt: Which PIN policy should Lock Screen v1 support?
    route: human_decides
    status: answered
    answer: Switchable touch-only vs PIN+touch (like auth-prompts-apply --pin); defer 'PIN once per boot' to Boot Unlock v2.
    affects: [intake:req-lock-screen-fido2-unlock]
    answered_by: human
    evidence: Owner confirmed switchable touch and PIN modes in Wants item 5 and the interview log.
  links:
    originates_from: [intake:obs-lock-screen-first]
- id: intake:q-lock-v1-shortcuts-default
  kind: question
  question:
    prompt: What default unlock method and method-switching shortcuts should Lock Screen v1 use (with Super unbound)?
    route: human_decides
    status: answered
    answer: Security key default (configurable to password-first); switch with Tab/arrows or Ctrl+K / Ctrl+P (Super stays unbound).
    affects: [intake:req-lock-screen-fido2-unlock]
    answered_by: human
    evidence: Owner confirmed the default and shortcuts in Wants item 6 and the interview log.
  links:
    originates_from: [intake:obs-lock-screen-first]
- id: intake:q-lock-v1-fingerprint
  kind: question
  question:
    prompt: Should ntw.lock preserve Omarchy 4.6's parallel fingerprint flow on laptops?
    route: human_decides
    status: answered
    answer: Yes ("can we work in fingerprint too") — preserve parallel fingerprint alongside password and security key.
    affects: [intake:req-lock-screen-fido2-unlock]
    answered_by: human
    evidence: Owner requested fingerprint support in Wants item 7 and confirmed it in the interview log.
  links:
    originates_from: [intake:obs-lock-fingerprint]
- id: intake:q-lock-v1-no-key-behavior
  kind: question
  question:
    prompt: When 0 FIDO keys are plugged in on a fresh lock, should ntw.lock auto-focus Password immediately?
    route: human_decides
    status: answered
    affects: [intake:req-lock-screen-fido2-unlock]
    answer: Focus Password immediately and preserve any typed password if a key is plugged in later.
    answered_by: human
    evidence: The interview records the owner's 2026-12-08 answer under Open questions and in the log.
  links:
    originates_from: [intake:obs-lock-screen-first]
- id: intake:q-boot-intake-timing
  kind: question
  question:
    prompt: Capture Boot Unlock (LUKS) intake requirements now or file Lock Screen v1 first?
    route: human_decides
    status: answered
    affects: [intake:req-lock-screen-fido2-unlock, intake:req-boot-luks-usb-fido2-unlock]
    answer: File Lock Screen v1 first, then capture Boot Unlock requirements.
    answered_by: human
    evidence: The interview records the owner's 2026-12-08 answer under Open questions and in the log.
  links:
    originates_from: [intake:obs-boot-and-lock-intake]
```

## Log

- **2026-12-08:** Started interview; owner chose Lock Screen first before Boot Unlock. Confirmed Omarchy 4.6's `omarchy.lock` is already a Quickshell service plugin with separate `omarchy-lock-password` and `omarchy-lock-fingerprint` `PamContext` flows.
- **2026-12-08:** Owner confirmed Lock Screen v1 scope (all 3 desktops, laptop pilot first), PIN policy (switchable touch-only vs PIN+touch; defer once-per-boot to Boot Unlock v2), default/shortcuts (Security key default, Tab/arrows + Ctrl+K/Ctrl+P, Super unbound), and fingerprint included.
- **2026-12-08:** Owner confirmed no-key auto-focus Password rule and Boot Unlock v1 requirements (USB keyfile 10 s → any of 3 YubiKeys with PIN+touch → passphrase fallback; boot PIN independent of lock-screen PIN; reboot-test main USB first, then laptop pilot before main). Filed both Proposed requests.
