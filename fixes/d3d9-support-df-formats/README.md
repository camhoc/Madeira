# d3d9-support-df-formats (TEST SWITCH, changes nothing by default)

Written Dec 4 2026 (evening MT) from the Discord scan: Batman: Arkham Asylum shows big hard-edged rectangular shadows on DXMT d3d9 (player on 0.2.180, iPhone16,2).
Status: WRITTEN. Not compiled, not device-tested. The patch applies on the dxmt pin 3d62913 together with 0001 (checked with git apply).

## Why
Cause of the shadows is UNPROVEN. Our own 183 Batman log shows both shadow paths advertised:

    CheckDeviceFormat ... usage=DEPTHSTENCIL rtype=TEXTURE fmt=D24X8 -> hr 0x00000000
    CheckDeviceFormat ... usage=DEPTHSTENCIL rtype=TEXTURE fmt='DF24' -> hr 0x00000000

Real cards offered one or the other (DF24/Fetch4 on ATI, hardware PCF on NVIDIA). DXVK hides the DF formats on NVIDIA (PR 4010) and has turned them off per game: Borderlands 2, another Unreal Engine 3 game (PR 1678, "render path seems to be broken"), and Prototype (PR 4011). DXMT always advertises them and had no option.

## Change
build/dxmt-patches/0002-d3d9-support-df-formats.patch: DXMT reads `d3d9.supportDFFormats` (default True). False = CheckDeviceFormat says no to DF24 and DF16. Logs once `[d3d9-support-df-formats] DF24 / DF16 are not advertised`.

## Test (Batman: Arkham Asylum's own config)

    dxmt = d3d9.supportDFFormats=False

If the shadows are right with it, the follow-up is a recommended-settings entry for the game (and a look at DXMT's DF24/Fetch4 path). If nothing changes, this lead is dead; delete the line.

## Off switch
It is off unless a game config sets the line above. Remove the line to go back.

## Credit / licence
Option name and idea from DXVK (zlib/libpng licence). No DXVK code copied.

## Not checked
iOS / PE compile of DXMT with the patch; whether Batman reads these probes at all for its shadow choice (inferred from UE3 behaviour, not from a log line).
