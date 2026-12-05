# tls-alert-trace (DIAGNOSTIC LOGGING SWITCH, off by default)

Written Dec 4 2026 (evening MT) for the GTA V Enhanced (Epic) sign-in wall. Wine diff against willfaust/wine ddf92ba (the 0.2.181 pin): dlls/ntdll/unix/socket.c, inside the existing [sock-tl] timeline. `git apply --check` passes on that pin. Not compiled, not device-tested.

## Why
Player log (0.2.181, iPad17,2): `[epic_auth] LoginCompleteCallback :: Login Failed - Error Code: EOS_UnexpectedError`, Code 142. Cause UNPROVEN.
What the log does show:
- 0 `gnutls_handshake FAILED` and 0 `handshake FATAL ALERT` lines, so Wine's own TLS (schannel) did not fail.
- One connection made by the launcher process (owner=160) right after `[dns] ... "api.epicgames.dev" "443"` ended as `[sock-tl] fd=1804 gen=117 port=443 ... tx=2/251B rx=1/2701B alerts=1 post=NONE fate=abandoned`: an alert record after the server's first reply, in a TLS stack that is not schannel (the EOS SDK brings its own).
- [sock-tl] counts alerts but does not say who sent it or which alert it was.

## Change
With `env.MADEIRA_TLS_ALERT_TRACE = 1` in the game's config, each TLS alert record logs one line:

    [tls-alert] fd=.. gen=.. port=443 SENT by the program level=2 description=48 record-version=0303 after tx=../..B rx=../..B

Only the two alert bytes are printed (no payload, no tokens). 48 = unknown_ca, 46 = certificate_unknown, 42 = bad_certificate, 40 = handshake_failure, 70 = protocol_version. An encrypted alert logs its length only.

## How to read the result
- SENT by the program, 48/46/42: the EOS SDK rejects Epic's certificate (root store or clock). Next: look at what crypt32 hands it.
- RECEIVED from the server, 40/70: the server refuses our hello (cipher or version).
- No [tls-alert] line near the EOS error: the failure is not in the TLS handshake; look at the exchange code / fake Epic launcher arguments instead.

## Off switch
Off unless the env line is set. It is a trace, not a bypass (rule 15 does not apply: it changes no behaviour).

## Not checked
Compile; whether the fd=1804 connection is the EOS login request (timing: the launcher's own log puts the error about 2 minutes before that connection if its clock matches the device's, so it may be a later retry).
