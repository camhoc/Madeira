# external-validate-stat: stop a stuck external drive from freezing the whole app (Dec 6 2026, thread "Fix Madeira 190 opening to black on iPad")
Cameron: 190 opens black with the exFAT drive connected; fine with it unplugged.

## Proof (checked: Madeira-2026-12-06-133501.ips.txt, the driver's crash report, parsed by me)
- Termination: FRONTBOARD 0x8BADF00D, "Failed to terminate gracefully after 5.0s", WatchdogVisibility Foreground, app launched 13:34:01.55, killed 13:35:00.75.
- Thread `madeira.external-mount-launch`: `__getattrlist <- MountInfoPrepare <- URL.resourceValues <- ExternalDrives.validateRoot <- mountAll <- mountAllAtLaunch`. It is the only thread running; it is stuck in the kernel call on the drive.
- Five other threads wait in `__ulock_wait2 <- _os_unfair_lock_lock_slow <- MountInfoPrepare`: the MAIN thread (GOGLibrary.writeCache -> Data.write -> url(for:appropriateFor:) -> getResourceValue), LibraryCoverCache.trimDisk, CrashReports.resendPending, UIKit scene persistence, and CFNetwork's URL cache. So any URL resource lookup on ANY path (even Documents) blocks while the drive call holds CoreServices' MountInfo lock. That is why the main thread hangs although the drive open is already off the main thread (fix of Nov 29).
- Inference (unproven): the lock is held for the whole stuck getattrlist. Same shape as the 13:34 log (last line "[external] ... opening", no closing line).

## The patch (external-validate-stat-1.patch; apply at the Madeira root with `patch -p1`; touches app/Madeira/ExternalDrives.swift and ExternalStorage.swift)
validateRoot and ExternalStorageIdentity.verify use stat()/lstat() instead of URL.resourceValues/checkResourceIsReachable. stat does not take the MountInfo lock, so a stuck drive blocks only the mount thread. Checked: `patch -p1 --dry-run` against the 190 source zip files applies clean. NOT compiled (no Swift here): the build/laptop compile check must run it (uses Darwin.stat, S_IFMT, S_IFDIR, S_IFREG).
## Off switch
`env.MADEIRA_EXTERNAL_STAT_VALIDATE = 0` (default on) restores the old URL calls.
## Not covered (said plainly)
Other code that reads drive paths through URL resource values (game page sizes, batch move, storage scan) can still take the lock if the drive is stuck at that moment. This removes the launch trigger only. If the black screen persists, the next step is a timeout around those calls.
## Test (retest row to add)
Drive connected, launch 190+ (fresh and after a force close) 5 times: the library must draw; the log may show "[external] ... unavailable" or a late "opened", never a blank screen. Drive in an iPad restart state vs not: note which.
