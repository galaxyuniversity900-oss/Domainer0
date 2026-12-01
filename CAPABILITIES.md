# CAPABILITIES.md

## Execution boundary (honest)

This assistant session can inspect and modify repository files through the connected GitHub integration and can read GitHub Actions metadata/logs when available. It cannot directly execute shell commands or Gradle in a local checkout, read the user's local disk, browse a live AOSP checkout, resolve Maven artifacts independently, or execute Android code generation (KSP/Hilt/Room/Compose) outside a real CI build. It cannot guarantee memory continuity across separate sessions.

| Limitation | Compensating control | Residual risk | Exact human command |
|---|---|---|---|
| Cannot execute shell/Gradle locally | Add reproducible Gradle tasks to CI; inspect exact workflow logs and artifacts | CI environment differs from the target phone/device | `cd android && gradle :app:assembleDebug` |
| Cannot read local disk | Use GitHub branch tree and file-content APIs; request user-provided device logs when needed | Uncommitted local changes are invisible | `git status --short && git diff` |
| Cannot browse AOSP live | Treat platform behavior not established by repository evidence as a hypothesis; use official Android SDK documentation and runtime probes | Device/OEM behavior can differ | `adb shell getprop ro.build.version.sdk && adb shell getprop ro.build.version.release` |
| Cannot resolve Maven independently | Declare dependency coordinates and let Gradle CI resolve them; retain dependency-resolution output | Repository outages, artifact removal, metadata drift | `cd android && gradle --no-daemon --stacktrace :app:dependencies` |
| Cannot run KSP/Hilt/Room/Compose codegen independently | Require the real Gradle compile/build task in CI; do not infer generated-code correctness from source inspection | Codegen failures remain unknown until the task completes | `cd android && gradle --no-daemon --stacktrace :app:compileDebugKotlin` |
| Cannot persist memory across sessions | Maintain this file, FILE_INDEX.md, ERROR_LEDGER.md, and a round record in the repository | A future session may not receive prior conversational context | `git log -8 --oneline -- CAPABILITIES.md FILE_INDEX.md ERROR_LEDGER.md` |

## Evidence tiers

1. EXECUTION-VERIFIED — exact output from a completed command or CI step.
2. SOURCE-VERIFIED — repository source with path and line reference.
3. STRUCTURAL — directly readable from emitted source, not executed.
4. KNOWLEDGE-BASED — external/general technical knowledge.
5. INTUITION — reasoned possibility only.

Only tiers 1–3 can justify CRITICAL classification. Tiers 4–5 are hypotheses. No build/test claim is upgraded without a completed execution result tied to the exact commit.

## Current round boundary

Round 1 is documentation and inventory only. No Gradle build files are changed in this round. The Android and Windows code present on the branch remain unverified unless a completed CI run for the current HEAD proves otherwise.

## Human commands

Run from the repository root unless noted:

```bash
git status --short
git diff --check
cd android
gradle --no-daemon --stacktrace :app:assembleDebug
gradle --no-daemon --stacktrace :app:testDebugUnitTest
gradle --no-daemon --stacktrace :app:lintDebug
```

Device installation (after a successful APK build):

```bash
adb install -r app/build/outputs/apk/debug/app-debug.apk
adb logcat -c
adb shell monkey -p com.domainsentinel.app.debug 1
adb logcat -d -t 2000
```

Expected command outcomes are not asserted in this file. The first human/CI execution supplies the evidence.
