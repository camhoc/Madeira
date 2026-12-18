// SPDX-License-Identifier: GPL-3.0-or-later
// Madeira Converter Exception: see LICENSE-EXCEPTION.md
//
// The WireGuard loopback reflector the JIT helper runs for the duration of a
// built-in enable session, so it keeps answering while the debugger has
// Madeira — the app's own reflector, and the JIT target — suspended. The
// implementation is build/rppairing-ios/src/wireguard.rs, linked as
// libmadeira_rppairing.a (-lmadeira_rppairing); the declarations live in
// app/Madeira/MadeiraRPPairing.h, which HEADER_SEARCH_PATHS points at.
#import "MadeiraRPPairing.h"