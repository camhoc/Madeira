// SPDX-License-Identifier: GPL-3.0-or-later
// Madeira Converter Exception: see LICENSE-EXCEPTION.md

//! The WireGuard app as the loopback VPN, answered from here.
//!
//! Madeira, StikJIT and StikDebug reach this iPhone's lockdownd
//! (10.7.0.1:62078) and its remote-pairing service (10.7.0.1:49152) through
//! the device's own address, 10.7.0.1. LocalDevVPN used to hand those packets
//! back inside its own tunnel; it is gone from the App Store, and sideloading
//! it now needs a paid developer account with the VPN entitlement. The
//! WireGuard app does the carrying instead: its tunnel (Address 10.7.0.10/24,
//! AllowedIPs 10.7.0.1/32, Endpoint 127.0.0.1:51820 — [`CONFIG`]) sends every
//! packet for 10.7.0.1, encrypted, to this iPhone's own loopback. WireGuard
//! cannot reflect packets by itself, so something has to answer there as a
//! WireGuard server: this module, decrypting each packet, swapping its source
//! and destination addresses and re-encrypting it back. That is what
//! LocalDevVPN did, and what SideStore's em_proxy and siboot do; the loopback
//! works with whichever of them holds the port.
//!
//! The protocol is the WireGuard paper's (Noise_IKpsk2_25519_ChaChaPoly_BLAKE2s,
//! no preshared key), the one wireguard-go — the iOS WireGuard app — speaks.
//! A responder answers handshakes and reflects transport packets; it also
//! starts a handshake of its own when a packet comes under keys it does not
//! have, so the tunnel comes back by itself when Madeira restarts while
//! WireGuard kept its session. Swapping two addresses changes neither the IPv4
//! checksum nor TCP's or UDP's, so a packet goes back as it came.
//!
//! The keys are SideStore's em_proxy keys (SideStore/em_proxy, keys/), which
//! SideStore.conf publishes: public on purpose, because the tunnel only ever
//! carries this iPhone's own packets, from and to 127.0.0.1. A tunnel a
//! SideStore user already has works with this side answering it too, whichever
//! holds the port. [`CONFIG`] leaves out PersistentKeepalive: with nothing
//! answering while Madeira is closed, WireGuard would keep trying every few
//! seconds.
//!
//! Answering needs no entitlement — a plain UDP socket on the loopback, not a
//! packet tunnel provider. The app side (app/Madeira/JITSetup.swift) starts it
//! while it needs the loopback and checks it through LoopbackProbe
//! (app/Madeira/JITNetwork.swift), which only succeeds when this side is
//! answering.
//!
//! The message layout and key schedule are the WireGuard protocol's, verified
//! against boringtun (the wireguard-go-compatible implementation): a 148-byte
//! INITIATION, a 92-byte RESPONSE, a DATA packet with 32 bytes of overhead,
//! mac1 a keyed BLAKE2s-128 at the end of each handshake message.

use std::collections::HashMap;
use std::ffi::{c_char, CString};
use std::io::ErrorKind;
use std::net::{Ipv4Addr, SocketAddrV4, UdpSocket};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::thread::{self, JoinHandle};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use base64::Engine as _;
use blake2::digest::consts::U16;
use blake2::digest::{Digest, Mac};
use blake2::{Blake2s256, Blake2sMac};
use chacha20poly1305::aead::{Aead, Payload};
use chacha20poly1305::{ChaCha20Poly1305, Key, KeyInit, Nonce};
use hmac::SimpleHmac;
use x25519_dalek::{PublicKey, StaticSecret};

/// Where WireGuard sends: the Endpoint in [`CONFIG`].
pub const ADDRESS: SocketAddrV4 = SocketAddrV4::new(Ipv4Addr::LOCALHOST, 51820);

/// em_proxy's keys (SideStore/em_proxy, keys/): this side is the server, the
/// WireGuard app the client. Public on purpose: the tunnel only ever carries
/// this iPhone's own packets, from and to 127.0.0.1.
const SERVER_PRIVATE: &str = "UI+sCDEketXDq6vOAidLe0mYiHogMh1TA2zg3CqlxEA=";
const CLIENT_PUBLIC: &str = "ow01dGyrgRSrjln9bGb6fx0FwY5XKSVMTaoKQ2GDSkM=";

/// What the WireGuard app imports, as `MadeiraLoopback.conf`. The keys are
/// SideStore.conf's, so a tunnel a SideStore user already has works too.
pub const CONFIG: &str = "[Interface]
PrivateKey = AIIeeUDvk3NeAFJ9BWCQvPJize/9WZibMnGJ/0rt5k4=
Address = 10.7.0.10/24

[Peer]
PublicKey = kHDoekeYhBvfW9a9UQ+UCmpbG423eejTjcjW+DT+JF0=
AllowedIPs = 10.7.0.1/32
Endpoint = 127.0.0.1:51820
";

const CONSTRUCTION: &[u8] = b"Noise_IKpsk2_25519_ChaChaPoly_BLAKE2s";
const IDENTIFIER: &[u8] = b"WireGuard v1 zx2c4 Jason@zx2c4.com";
const LABEL_MAC1: &[u8] = b"mac1----";
/// The preshared key the construction name asks for; WireGuard's is zero.
const PSK: [u8; 32] = [0; 32];
const INITIATION: u8 = 1;
const RESPONSE: u8 = 2;
const DATA: u8 = 4;
/// The fixed sizes wireguard-go parses on, reserved bytes included.
const INITIATION_LEN: usize = 148;
const RESPONSE_LEN: usize = 92;
/// TAI64N's epoch offset, so a timestamp reads as a time.
const TAI64_BASE: u64 = 0x4000_0000_0000_000a;

/// WireGuard makes new keys every 2 minutes; older ones are let go.
const SESSION_LIFE: Duration = Duration::from_secs(300);
const SESSIONS_KEPT: usize = 16;
/// Between handshakes this side starts itself.
const INITIATE_EVERY: Duration = Duration::from_secs(2);
/// Between tries while another app holds the port.
const BIND_RETRY: Duration = Duration::from_secs(3);
/// How long a read waits, so a stop is seen within it.
const READ_WAIT: Duration = Duration::from_millis(200);

/// What [`status`] reports: not running, answering, or another app holds the
/// port (in which case the loopback still works through that app).
pub const STATUS_STOPPED: i32 = 0;
pub const STATUS_ANSWERING: i32 = 1;
pub const STATUS_TAKEN: i32 = 2;

// ---------------------------------------------------------------------------
// The protocol's primitives
// ---------------------------------------------------------------------------

type Hmac = SimpleHmac<Blake2s256>;

/// A key as WireGuard writes it.
fn key(base64: &str) -> [u8; 32] {
    base64::engine::general_purpose::STANDARD
        .decode(base64)
        .ok()
        .and_then(|b| b.try_into().ok())
        .unwrap_or([0; 32])
}

fn hash(parts: &[&[u8]]) -> [u8; 32] {
    let mut h = Blake2s256::new();
    for part in parts {
        Digest::update(&mut h, part);
    }
    h.finalize().into()
}

/// Keyed BLAKE2s, 16 bytes: mac1.
fn mac(key: &[u8; 32], data: &[u8]) -> [u8; 16] {
    let mut m = <Blake2sMac<U16> as KeyInit>::new_from_slice(key).expect("a 32-byte key");
    Mac::update(&mut m, data);
    m.finalize().into_bytes().into()
}

fn hmac(key: &[u8], parts: &[&[u8]]) -> [u8; 32] {
    let mut m = <Hmac as KeyInit>::new_from_slice(key).expect("HMAC takes any key");
    for part in parts {
        Mac::update(&mut m, part);
    }
    m.finalize().into_bytes().into()
}

/// The handshake's key derivation: one chaining key and N keys out of it.
fn kdf<const N: usize>(key: &[u8; 32], data: &[u8]) -> [[u8; 32]; N] {
    let t0 = hmac(key, &[data]);
    let mut out = [[0u8; 32]; N];
    let mut last: &[u8] = &[];
    for i in 0..N {
        out[i] = hmac(&t0, &[last, &[i as u8 + 1]]);
        last = &out[i];
    }
    out
}

fn nonce(counter: u64) -> Nonce {
    let mut n = [0u8; 12];
    n[4..].copy_from_slice(&counter.to_le_bytes());
    Nonce::from(n)
}

fn cipher(key: &[u8; 32]) -> ChaCha20Poly1305 {
    ChaCha20Poly1305::new(Key::from_slice(key))
}

fn seal(key: &[u8; 32], plain: &[u8], ad: &[u8]) -> Vec<u8> {
    cipher(key)
        .encrypt(&nonce(0), Payload { msg: plain, aad: ad })
        .expect("sealing in memory doesn't fail")
}

fn open(key: &[u8; 32], sealed: &[u8], ad: &[u8]) -> Option<Vec<u8>> {
    cipher(key).decrypt(&nonce(0), Payload { msg: sealed, aad: ad }).ok()
}

fn dh(private: &StaticSecret, public: &[u8]) -> [u8; 32] {
    let public: [u8; 32] = public.try_into().unwrap_or([0; 32]);
    private.diffie_hellman(&PublicKey::from(public)).to_bytes()
}

fn random<const N: usize>() -> [u8; N] {
    let mut out = [0u8; N];
    getrandom::getrandom(&mut out).expect("the system's random numbers");
    out
}

/// A new key pair: the private key and its public key.
fn ephemeral() -> (StaticSecret, [u8; 32]) {
    let private = StaticSecret::from(random::<32>());
    let public = PublicKey::from(&private).to_bytes();
    (private, public)
}

fn tai64n() -> [u8; 12] {
    let now = SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default();
    let mut stamp = [0u8; 12];
    stamp[..8].copy_from_slice(&(TAI64_BASE + now.as_secs()).to_be_bytes());
    stamp[8..].copy_from_slice(&now.subsec_nanos().to_be_bytes());
    stamp
}

/// BLAKE2s of the construction name, the handshake's first chaining key.
fn c0() -> [u8; 32] {
    hash(&[CONSTRUCTION])
}

fn h0() -> [u8; 32] {
    hash(&[&c0(), IDENTIFIER])
}

// ---------------------------------------------------------------------------
// Sessions and handshakes
// ---------------------------------------------------------------------------

/// One set of transport keys, under the index this side gave it.
struct Session {
    /// The index WireGuard gave it: what goes on every message to it.
    peer: [u8; 4],
    send: ChaCha20Poly1305,
    recv: ChaCha20Poly1305,
    counter: u64,
    /// The last counter decrypted from the app: a replay goes no further.
    last_recv: Option<u64>,
    created: Instant,
}

impl Session {
    fn new(peer: [u8; 4], send: &[u8; 32], recv: &[u8; 32]) -> Self {
        Session {
            peer,
            send: cipher(send),
            recv: cipher(recv),
            counter: 0,
            last_recv: None,
            created: Instant::now(),
        }
    }

    /// A transport message for `plain` (empty: a keepalive).
    fn seal(&mut self, plain: &[u8]) -> Vec<u8> {
        let n = self.counter;
        self.counter += 1;
        let mut out = Vec::with_capacity(32 + plain.len());
        out.extend_from_slice(&[DATA, 0, 0, 0]);
        out.extend_from_slice(&self.peer);
        out.extend_from_slice(&n.to_le_bytes());
        out.extend(self.send.encrypt(&nonce(n), plain).expect("sealing in memory doesn't fail"));
        out
    }
}

/// This side's own handshake, waiting for WireGuard's answer.
struct Handshake {
    index: [u8; 4],
    ck: [u8; 32],
    h: [u8; 32],
    ephemeral: StaticSecret,
    sent: Instant,
}

/// The server's side of the protocol, without the socket: a message in, at
/// most one message back to where it came from.
struct Responder {
    private: StaticSecret,
    public: [u8; 32],
    /// The app's static public key: what an initiation must carry.
    peer: [u8; 32],
    static_dh: [u8; 32],
    /// mac1's key on what comes in and on what goes out.
    mac1_in: [u8; 32],
    mac1_out: [u8; 32],
    h_as_responder: [u8; 32],
    h_as_initiator: [u8; 32],
    sessions: HashMap<[u8; 4], Session>,
    pending: Option<Handshake>,
    last_timestamp: [u8; 12],
    /// When a packet last decrypted.
    seen: Option<Instant>,
    reflected: u64,
}

impl Responder {
    fn new(private: [u8; 32], peer: [u8; 32]) -> Self {
        let private = StaticSecret::from(private);
        let public = PublicKey::from(&private).to_bytes();
        let static_dh = dh(&private, &peer);
        let h0 = h0();
        Responder {
            mac1_in: hash(&[LABEL_MAC1, &public]),
            mac1_out: hash(&[LABEL_MAC1, &peer]),
            h_as_responder: hash(&[&h0, &public]),
            h_as_initiator: hash(&[&h0, &peer]),
            private,
            public,
            peer,
            static_dh,
            sessions: HashMap::new(),
            pending: None,
            last_timestamp: [0; 12],
            seen: None,
            reflected: 0,
        }
    }

    fn handle(&mut self, m: &[u8]) -> Option<Vec<u8>> {
        if m.len() < 4 || m[1..4] != [0, 0, 0] {
            return None;
        }
        match (m[0], m.len()) {
            (DATA, _) => self.on_data(m),
            (INITIATION, INITIATION_LEN) => self.on_initiation(m),
            (RESPONSE, RESPONSE_LEN) => self.on_response(m),
            // A cookie reply (WireGuard under load) is passed over: the next
            // try comes soon enough.
            _ => None,
        }
    }

    /// An index no session or pending handshake uses yet.
    fn index(&self) -> [u8; 4] {
        loop {
            let i = random::<4>();
            let pending = self.pending.as_ref().is_some_and(|p| p.index == i);
            if !self.sessions.contains_key(&i) && !pending {
                return i;
            }
        }
    }

    fn keep(&mut self, index: [u8; 4], session: Session) {
        self.sessions.retain(|_, s| s.created.elapsed() <= SESSION_LIFE);
        while self.sessions.len() >= SESSIONS_KEPT {
            let oldest = self.sessions.iter().min_by_key(|(_, s)| s.created).map(|(k, _)| *k);
            match oldest {
                Some(k) => self.sessions.remove(&k),
                None => break,
            };
        }
        self.sessions.insert(index, session);
    }

    /// mac1 over the message, then the reserved tail wireguard-go parses.
    fn signed(&self, mut msg: Vec<u8>) -> Vec<u8> {
        let mac1 = mac(&self.mac1_out, &msg);
        msg.extend_from_slice(&mac1);
        msg.extend_from_slice(&[0; 16]);
        msg
    }

    /// WireGuard's handshake, answered, with the keys kept.
    fn on_initiation(&mut self, m: &[u8]) -> Option<Vec<u8>> {
        if mac(&self.mac1_in, &m[..116])[..] != m[116..132] {
            return None;
        }
        let (sender, e_i) = (&m[4..8], &m[8..40]);
        let [ck] = kdf::<1>(&c0(), e_i);
        let h = hash(&[&self.h_as_responder, e_i]);
        let [ck, k] = kdf::<2>(&ck, &dh(&self.private, e_i));
        let s_i = open(&k, &m[40..88], &h)?;
        if s_i[..] != self.peer[..] {
            return None;
        }
        let h = hash(&[&h, &m[40..88]]);
        let [ck, k] = kdf::<2>(&ck, &self.static_dh);
        let stamp = open(&k, &m[88..116], &h)?;
        let h = hash(&[&h, &m[88..116]]);
        if stamp[..] <= self.last_timestamp[..] {
            return None; // replayed
        }
        self.last_timestamp.copy_from_slice(&stamp);

        let (ephemeral, e_r) = ephemeral();
        let [ck] = kdf::<1>(&ck, &e_r);
        let h = hash(&[&h, &e_r]);
        let [ck] = kdf::<1>(&ck, &dh(&ephemeral, e_i));
        let [ck] = kdf::<1>(&ck, &dh(&ephemeral, &s_i));
        let [ck, tau, k] = kdf::<3>(&ck, &PSK);
        let h = hash(&[&h, &tau]);
        let empty = seal(&k, &[], &h);
        let index = self.index();
        let mut msg = vec![RESPONSE, 0, 0, 0];
        msg.extend_from_slice(&index);
        msg.extend_from_slice(sender);
        msg.extend_from_slice(&e_r);
        msg.extend_from_slice(&empty);
        let [t_recv, t_send] = kdf::<2>(&ck, &[]);
        let peer: [u8; 4] = sender.try_into().ok()?;
        self.keep(index, Session::new(peer, &t_send, &t_recv));
        Some(self.signed(msg))
    }

    /// This side's own handshake, for a packet under keys it doesn't have.
    fn initiate(&mut self) -> Option<Vec<u8>> {
        if self.pending.as_ref().is_some_and(|p| p.sent.elapsed() < INITIATE_EVERY) {
            return None;
        }
        let (ephemeral, e_i) = ephemeral();
        let [ck] = kdf::<1>(&c0(), &e_i);
        let h = hash(&[&self.h_as_initiator, &e_i]);
        let [ck, k] = kdf::<2>(&ck, &dh(&ephemeral, &self.peer));
        let sealed_static = seal(&k, &self.public, &h);
        let h = hash(&[&h, &sealed_static]);
        let [ck, k] = kdf::<2>(&ck, &self.static_dh);
        let stamp = seal(&k, &tai64n(), &h);
        let h = hash(&[&h, &stamp]);
        let index = self.index();
        let mut msg = vec![INITIATION, 0, 0, 0];
        msg.extend_from_slice(&index);
        msg.extend_from_slice(&e_i);
        msg.extend_from_slice(&sealed_static);
        msg.extend_from_slice(&stamp);
        self.pending = Some(Handshake { index, ck, h, ephemeral, sent: Instant::now() });
        Some(self.signed(msg))
    }

    /// The answer to this side's own handshake: a keepalive confirms the keys.
    fn on_response(&mut self, m: &[u8]) -> Option<Vec<u8>> {
        let pending = self.pending.as_ref()?;
        if m[8..12] != pending.index || mac(&self.mac1_in, &m[..60])[..] != m[60..76] {
            return None;
        }
        let e_r = &m[12..44];
        let [ck] = kdf::<1>(&pending.ck, e_r);
        let h = hash(&[&pending.h, e_r]);
        let [ck] = kdf::<1>(&ck, &dh(&pending.ephemeral, e_r));
        let [ck] = kdf::<1>(&ck, &dh(&self.private, e_r));
        let [ck, tau, k] = kdf::<3>(&ck, &PSK);
        let h = hash(&[&h, &tau]);
        open(&k, &m[44..60], &h)?;
        let index = pending.index;
        self.pending = None;
        let [t_send, t_recv] = kdf::<2>(&ck, &[]);
        let peer: [u8; 4] = m[4..8].try_into().ok()?;
        let mut session = Session::new(peer, &t_send, &t_recv);
        let keepalive = session.seal(&[]);
        self.keep(index, session);
        Some(keepalive)
    }

    fn on_data(&mut self, m: &[u8]) -> Option<Vec<u8>> {
        if m.len() < 32 {
            return None;
        }
        let index: [u8; 4] = m[4..8].try_into().ok()?;
        let Some(session) = self.sessions.get_mut(&index) else {
            // Under keys this side lost: shake hands again, so the tunnel comes
            // back without waiting for the app to notice.
            return self.initiate();
        };
        let counter = u64::from_le_bytes(m[8..16].try_into().ok()?);
        if session.last_recv.is_some_and(|last| counter <= last) {
            return None; // a replay
        }
        let plain = session.recv.decrypt(&nonce(counter), &m[16..]).ok()?;
        session.last_recv = Some(counter);
        self.seen = Some(Instant::now());
        if plain.len() < 20 || plain[0] >> 4 != 4 {
            return None; // a keepalive, or not IPv4
        }
        let mut p = plain;
        let (source, rest) = p[12..20].split_at_mut(4);
        source.swap_with_slice(rest);
        self.reflected += 1;
        Some(session.seal(&p))
    }
}

// ---------------------------------------------------------------------------
// The server
// ---------------------------------------------------------------------------

#[derive(Default)]
struct State {
    bound: bool,
    /// Why the port isn't this side's, while it isn't.
    error: Option<String>,
    seen: Option<Instant>,
}

struct Shared {
    stop: AtomicBool,
    state: Mutex<State>,
}

/// A server on a thread of its own, until `stop`.
pub struct Server {
    shared: Arc<Shared>,
    thread: Option<JoinHandle<()>>,
}

impl Server {
    pub fn start(address: SocketAddrV4) -> Server {
        let shared = Arc::new(Shared { stop: AtomicBool::new(false), state: Mutex::new(State::default()) });
        let running = shared.clone();
        let thread = thread::Builder::new().name("wireguard".into()).spawn(move || run(&running, address)).ok();
        Server { shared, thread }
    }

    /// Lets the port go, once the thread has.
    pub fn stop(&mut self) {
        self.shared.stop.store(true, Ordering::SeqCst);
        if let Some(thread) = self.thread.take() {
            let _ = thread.join();
        }
    }

    /// A [`STATUS_*`] code, and how long ago a WireGuard packet last decrypted.
    pub fn status(&self) -> (i32, Option<Duration>) {
        if self.thread.as_ref().is_none_or(|t| t.is_finished()) {
            return (STATUS_STOPPED, None);
        }
        let state = self.shared.state.lock().unwrap_or_else(|e| e.into_inner());
        let code = if state.bound {
            STATUS_ANSWERING
        } else if state.error.is_some() {
            STATUS_TAKEN
        } else {
            STATUS_STOPPED
        };
        (code, state.seen.map(|t| t.elapsed()))
    }
}

impl Drop for Server {
    fn drop(&mut self) {
        self.stop();
    }
}

fn bind(address: SocketAddrV4, shared: &Shared) -> Option<UdpSocket> {
    let socket = match UdpSocket::bind(address) {
        Ok(socket) => socket,
        Err(e) => {
            let mut state = shared.state.lock().unwrap_or_else(|e| e.into_inner());
            state.bound = false;
            state.error = Some(format!("{address} is taken: {e}"));
            return None;
        }
    };
    if socket.set_read_timeout(Some(READ_WAIT)).is_err() {
        return None;
    }
    let mut state = shared.state.lock().unwrap_or_else(|e| e.into_inner());
    state.bound = true;
    state.error = None;
    Some(socket)
}

/// Waits `wait`, or less when a stop comes first.
fn pause(shared: &Shared, wait: Duration) {
    let until = Instant::now() + wait;
    while !shared.stop.load(Ordering::SeqCst) && Instant::now() < until {
        thread::sleep(Duration::from_millis(100));
    }
}

fn run(shared: &Shared, address: SocketAddrV4) {
    let mut responder = Responder::new(key(SERVER_PRIVATE), key(CLIENT_PUBLIC));
    let mut socket: Option<UdpSocket> = None;
    let mut buffer = vec![0u8; 65536];
    while !shared.stop.load(Ordering::SeqCst) {
        let Some(sock) = socket.as_ref() else {
            socket = bind(address, shared);
            if socket.is_none() {
                pause(shared, BIND_RETRY);
            }
            continue;
        };
        match sock.recv_from(&mut buffer) {
            Ok((n, from)) => {
                if let Some(reply) = responder.handle(&buffer[..n]) {
                    let _ = sock.send_to(&reply, from);
                }
                if let Some(seen) = responder.seen {
                    shared.state.lock().unwrap_or_else(|e| e.into_inner()).seen = Some(seen);
                }
            }
            Err(e) if matches!(e.kind(), ErrorKind::WouldBlock | ErrorKind::TimedOut | ErrorKind::Interrupted) => {}
            Err(_) => {
                if shared.stop.load(Ordering::SeqCst) {
                    break;
                }
                // Back from the background, iOS may have taken the socket.
                socket = None;
                shared.state.lock().unwrap_or_else(|e| e.into_inner()).bound = false;
                pause(shared, Duration::from_millis(200));
            }
        }
    }
    drop(socket);
    let mut state = shared.state.lock().unwrap_or_else(|e| e.into_inner());
    state.bound = false;
    state.error = None;
}

/// The app's one server, at [`ADDRESS`].
static SERVER: Mutex<Option<Server>> = Mutex::new(None);

fn start() {
    let mut server = SERVER.lock().unwrap_or_else(|e| e.into_inner());
    let running = server.as_ref().is_some_and(|s| s.thread.as_ref().is_some_and(|t| !t.is_finished()));
    if !running {
        *server = Some(Server::start(ADDRESS));
    }
}

fn stop() {
    if let Some(mut server) = SERVER.lock().unwrap_or_else(|e| e.into_inner()).take() {
        server.stop();
    }
}

fn status() -> (i32, Option<Duration>) {
    let server = SERVER.lock().unwrap_or_else(|e| e.into_inner());
    server.as_ref().map_or((STATUS_STOPPED, None), Server::status)
}

// ---------------------------------------------------------------------------
// FFI
// ---------------------------------------------------------------------------

/// Starts the responder at [`ADDRESS`] if it isn't running. Returns at once;
/// while another app holds the port it tries again every few seconds, and the
/// loopback works through that app meanwhile.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn madeira_loopback_start() {
    start();
}

/// Stops the responder and lets the port go. Returns once it has (a read's
/// wait at most).
#[unsafe(no_mangle)]
pub unsafe extern "C" fn madeira_loopback_stop() {
    stop();
}

/// A [`STATUS_*`] code, and in `*out_seen_ms` how many milliseconds ago a
/// WireGuard packet last decrypted, -1 when none. Another app holding the port
/// is not a failure: the loopback works through it.
///
/// # Safety
/// `out_seen_ms` must be null or point to writable memory for an `i64`.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn madeira_loopback_status(out_seen_ms: *mut i64) -> i32 {
    let (code, seen) = status();
    if !out_seen_ms.is_null() {
        unsafe {
            *out_seen_ms = seen.map_or(-1, |d| i64::try_from(d.as_millis()).unwrap_or(i64::MAX));
        }
    }
    code
}

/// [`CONFIG`], the profile WireGuard imports, for the share sheet. Free with
/// madeira_rppairing_string_free.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn madeira_loopback_config() -> *mut c_char {
    CString::new(CONFIG).unwrap_or_default().into_raw()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn b64(s: &str) -> [u8; 32] {
        base64::engine::general_purpose::STANDARD.decode(s).unwrap().try_into().unwrap()
    }

    fn responder() -> Responder {
        Responder::new(key(SERVER_PRIVATE), key(CLIENT_PUBLIC))
    }

    /// The WireGuard app's side, in this file's own terms: the same protocol
    /// code with the client's keys, so a second `Responder` plays the app.
    fn app() -> Responder {
        Responder::new(b64(config_value("PrivateKey")), b64(config_value("PublicKey")))
    }

    fn config_value(key: &str) -> &'static str {
        CONFIG
            .lines()
            .find_map(|l| l.strip_prefix(key).map(|v| v.trim_start_matches([' ', '=']).trim()))
            .unwrap()
    }

    fn udp4(src: [u8; 4], dst: [u8; 4]) -> Vec<u8> {
        let mut p = vec![0u8; 28];
        p[0] = 0x45;
        p[2..4].copy_from_slice(&28u16.to_be_bytes());
        p[9] = 17;
        p[12..16].copy_from_slice(&src);
        p[16..20].copy_from_slice(&dst);
        p[20..22].copy_from_slice(&40000u16.to_be_bytes());
        p[22..24].copy_from_slice(&40001u16.to_be_bytes());
        p
    }

    #[test]
    fn the_config_pairs_with_the_server() {
        let client = StaticSecret::from(b64(config_value("PrivateKey")));
        assert_eq!(PublicKey::from(&client).to_bytes(), b64(CLIENT_PUBLIC));
        let server = StaticSecret::from(b64(SERVER_PRIVATE));
        assert_eq!(PublicKey::from(&server).to_bytes(), b64(config_value("PublicKey")));
        assert_eq!(config_value("Endpoint"), ADDRESS.to_string());
        assert_eq!(config_value("AllowedIPs"), "10.7.0.1/32");
        assert_eq!(config_value("Address"), "10.7.0.10/24");
        assert!(!CONFIG.contains("PersistentKeepalive"));
    }

    #[test]
    fn the_noise_constants_are_wireguards() {
        let hex = |b: [u8; 32]| b.iter().map(|x| format!("{x:02x}")).collect::<String>();
        assert_eq!(hex(c0()), "60e26daef327efc02ec335e2a025d2d016eb4206f87277f52d38d1988b78cd36");
        assert_eq!(hex(h0()), "2211b361081ac566691243db458ad5322d9c6c662293e8b70ee19c65ba079ef3");
    }

    #[test]
    fn a_packet_goes_back_with_its_addresses_swapped() {
        let mut server = responder();
        let mut client = app();
        // The app shakes hands first, as it does when a tunnel comes up.
        let initiation = client.initiate().expect("a handshake");
        assert_eq!(initiation.len(), INITIATION_LEN);
        let response = server.handle(&initiation).expect("an answer");
        assert_eq!(response.len(), RESPONSE_LEN);
        assert!(client.handle(&response).is_some(), "the app confirms with a keepalive");

        // The app sends under the keys it has now.
        let (index, session) = client.sessions.iter_mut().next().unwrap();
        let index = *index;
        let packet = udp4([10, 7, 0, 10], [10, 7, 0, 1]);
        let sealed = session.seal(&packet);
        let back = server.handle(&sealed).expect("the packet back");
        let session = client.sessions.get_mut(&index).unwrap();
        let counter = u64::from_le_bytes(back[8..16].try_into().unwrap());
        let plain = session.recv.decrypt(&nonce(counter), &back[16..]).unwrap();
        assert_eq!(plain[12..16], [10, 7, 0, 1], "the destination becomes the source");
        assert_eq!(plain[16..20], [10, 7, 0, 10], "the source becomes the destination");
        assert_eq!(plain[20..], packet[20..], "the payload is untouched");
        assert_eq!(server.reflected, 1);
    }

    #[test]
    fn a_replayed_counter_goes_nowhere() {
        let mut server = responder();
        let mut client = app();
        let initiation = client.initiate().unwrap();
        let response = server.handle(&initiation).unwrap();
        client.handle(&response).unwrap();
        let (index, session) = client.sessions.iter_mut().next().unwrap();
        let index = *index;
        let sealed = session.seal(&udp4([10, 7, 0, 10], [10, 7, 0, 1]));
        assert!(server.handle(&sealed).is_some(), "the first goes through");
        // The same counter again is a replay.
        assert!(server.handle(&sealed).is_none(), "the replay is dropped");
        let _ = index;
    }

    #[test]
    fn the_apps_handshake_is_answered_once() {
        let mut server = responder();
        let mut client = app();
        let initiation = client.initiate().unwrap();
        let response = server.handle(&initiation).expect("an answer");
        // The same handshake again is a replay, by timestamp.
        assert!(server.handle(&initiation).is_none());
        assert!(client.handle(&response).is_some());
        // A handshake under another key isn't answered.
        let mut stranger = Responder::new(random::<32>(), b64(config_value("PublicKey")));
        assert!(server.handle(&stranger.initiate().unwrap()).is_none());
    }

    #[test]
    fn a_packet_under_unknown_keys_starts_a_handshake() {
        let mut server = responder();
        let unknown = [DATA, 0, 0, 0, 9, 9, 9, 9, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0];
        let initiation = server.handle(&unknown).expect("a handshake");
        assert_eq!(initiation.len(), INITIATION_LEN);
        // Too soon for another.
        assert!(server.handle(&unknown).is_none());
        // The app answers, and the keepalive confirms the keys.
        let mut client = app();
        let response = client.handle(&initiation).expect("an answer");
        assert_eq!(response.len(), RESPONSE_LEN);
        let keepalive = server.handle(&response).expect("a keepalive");
        assert!(client.handle(&keepalive).is_none());
        assert!(client.seen.is_some());
    }

    #[test]
    fn ipv6_is_dropped() {
        let mut server = responder();
        let mut client = app();
        let initiation = client.initiate().unwrap();
        let response = server.handle(&initiation).unwrap();
        client.handle(&response).unwrap();
        let (index, session) = client.sessions.iter_mut().next().unwrap();
        let index = *index;
        let mut v6 = vec![0u8; 40];
        v6[0] = 0x60;
        let sealed = session.seal(&v6);
        assert!(server.handle(&sealed).is_none());
        let _ = index;
    }

    fn free_port() -> u16 {
        UdpSocket::bind("127.0.0.1:0").unwrap().local_addr().unwrap().port()
    }

    #[test]
    fn a_taken_port_is_tried_again_and_let_go() {
        let port = free_port();
        let address = SocketAddrV4::new(Ipv4Addr::LOCALHOST, port);
        let other = UdpSocket::bind(address).unwrap();
        let mut server = Server::start(address);
        let wait = |code: i32, server: &Server| {
            let until = Instant::now() + Duration::from_secs(5);
            while server.status().0 != code && Instant::now() < until {
                thread::sleep(Duration::from_millis(20));
            }
            server.status().0
        };
        assert_eq!(wait(STATUS_TAKEN, &server), STATUS_TAKEN, "another app holds the port");
        drop(other);
        assert_eq!(wait(STATUS_ANSWERING, &server), STATUS_ANSWERING, "it retries and binds");
        server.stop();
        assert_eq!(server.status().0, STATUS_STOPPED);
        // The port is free again.
        UdpSocket::bind(address).unwrap();
    }
}