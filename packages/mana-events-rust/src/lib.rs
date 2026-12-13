// SPDX-License-Identifier: GPL-2.0-only
#![no_std]
// One instance per dedicated ucode process. No heap or threads in the policy.
use core::{
    cell::UnsafeCell,
    ffi::{c_char, c_void, CStr},
    ptr::null_mut,
    sync::atomic::{AtomicBool, Ordering},
};

const GROUPS: [&str; 5] = ["dns", "dhcp", "wan", "wifi", "service"];
const KEYS: [(usize, &str); 21] = [
    (0, "ok"),
    (0, "timeout"),
    (0, "refused"),
    (0, "servfail"),
    (0, "nxdomain"),
    (0, "unknown"),
    (1, "ok"),
    (1, "nak"),
    (1, "timeout"),
    (1, "conflict"),
    (1, "unknown"),
    (2, "ok"),
    (2, "down"),
    (2, "unknown"),
    (3, "ok"),
    (3, "lost"),
    (3, "unknown"),
    (4, "ok"),
    (4, "stop"),
    (4, "failed"),
    (4, "unknown"),
];
const N: usize = KEYS.len();
const ACTIONS: [&str; 4] = ["observe", "healthy", "would-recheck", "circuit-open"];

#[derive(Clone, Copy)]
struct Fact {
    seq: i64,
    last: i64,
    at: i64,
    end: i64,
    incident: i64,
    key: usize,
    code: i64,
    action: usize,
    repeat: i64,
}
const EMPTY: Fact = Fact {
    seq: 0,
    last: 0,
    at: 0,
    end: 0,
    incident: 0,
    key: 0,
    code: 0,
    action: 0,
    repeat: 0,
};
#[derive(Clone, Copy)]
struct Incident {
    id: i64,
    healthy: bool,
    next: i64,
    tries: usize,
}
struct Ring<const L: usize> {
    items: [Fact; L],
    start: usize,
    len: usize,
}
impl<const L: usize> Ring<L> {
    const fn new() -> Self {
        Self {
            items: [EMPTY; L],
            start: 0,
            len: 0,
        }
    }
    fn push(&mut self, f: Fact) -> bool {
        let full = self.len == L;
        self.items[(self.start + self.len) % L] = f;
        if full {
            self.start = (self.start + 1) % L
        } else {
            self.len += 1
        }
        full
    }
}
struct Engine {
    seq: i64,
    critical: i64,
    rejected: i64,
    merged: i64,
    emitted: i64,
    overwritten: i64,
    counts: [i64; N],
    order: [usize; N],
    pending: usize,
    waiting: [Fact; N],
    incidents: [Incident; 5],
    normal: Ring<32>,
    urgent: Ring<16>,
}
impl Engine {
    const fn new() -> Self {
        Self {
            seq: 0,
            critical: 0,
            rejected: 0,
            merged: 0,
            emitted: 0,
            overwritten: 0,
            counts: [0; N],
            order: [0; N],
            pending: 0,
            waiting: [EMPTY; N],
            incidents: [Incident {
                id: 0,
                healthy: false,
                next: 0,
                tries: 0,
            }; 5],
            normal: Ring::new(),
            urgent: Ring::new(),
        }
    }
    fn emit(&mut self, f: Fact, urgent: bool) {
        let lost = if urgent {
            self.urgent.push(f)
        } else {
            self.normal.push(f)
        };
        self.overwritten += lost as i64;
        self.emitted += 1
    }
    fn drain(&mut self) {
        for i in 0..self.pending {
            let k = self.order[i];
            self.emit(self.waiting[k], false);
            self.waiting[k] = EMPTY;
        }
        self.pending = 0
    }
    fn ingest(&mut self, key: usize, code: i64, now: i64) -> i64 {
        let (group, reason) = KEYS[key];
        let healthy = reason == "ok";
        self.seq += 1;
        self.counts[key] += 1;
        let state = &mut self.incidents[group];
        if state.id == 0 || state.healthy != healthy {
            *state = Incident {
                id: self.seq,
                healthy,
                next: now.saturating_add(3000000),
                tries: 0,
            }
        }
        let mut action = if healthy { 1 } else { 0 };
        if matches!(reason, "timeout" | "lost" | "down" | "stop") {
            if state.tries == 3 {
                action = 3
            } else if now >= state.next {
                action = 2;
                state.next = now.saturating_add(1000000 << state.tries);
                state.tries += 1
            }
        }
        let high = matches!(reason, "failed" | "conflict" | "down");
        let prev = &mut self.waiting[key];
        if !high
            && prev.seq != 0
            && prev.code == code
            && prev.incident == state.id
            && prev.action == action
        {
            prev.repeat += 1;
            prev.last = self.seq;
            prev.end = now;
            self.merged += 1;
            return 1;
        }
        let f = Fact {
            seq: self.seq,
            last: self.seq,
            at: now,
            end: now,
            incident: state.id,
            key,
            code,
            action,
            repeat: 1,
        };
        if high {
            self.critical += 1;
            self.emit(f, true);
            return 1;
        }
        let first = self.pending == 0;
        let old = *prev;
        if old.seq != 0 {
            self.emit(old, false)
        } else {
            self.order[self.pending] = key;
            self.pending += 1
        }
        self.waiting[key] = f;
        if first {
            2
        } else {
            1
        }
    }
}

// Narrow libucode ABI at 85922056. Borrow arguments only for this callback.
// Every allocated return value is handed to the VM exactly once.
type V = *mut c_void;
type Callback = unsafe extern "C" fn(V, usize) -> V;
extern "C" {
    fn uc_vm_stack_peek(vm: V, offset: usize) -> V;
    fn ucv_type(v: V) -> i32;
    fn ucv_object_length(v: V) -> usize;
    fn ucv_object_get(v: V, k: *const c_char, found: *mut bool) -> V;
    fn ucv_int64_get(v: V) -> i64;
    fn ucv_int64_new(n: i64) -> V;
    fn ucv_string_length(v: V) -> usize;
    fn _ucv_string_get(v: *mut V) -> *const u8;
    fn ucv_string_new_length(s: *const u8, len: usize) -> V;
    fn ucv_array_new(vm: V) -> V;
    fn ucv_array_push(arr: V, item: V) -> V;
    fn ucv_object_new(vm: V) -> V;
    fn ucv_object_add(o: V, k: *const c_char, v: V) -> bool;
    fn ucv_cfunction_new(k: *const c_char, f: Callback) -> V;
    fn abort() -> !;
}
#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    unsafe { abort() }
}

unsafe fn parse(vm: V) -> Option<(usize, i64, i64)> {
    let obj = uc_vm_stack_peek(vm, 1);
    let tick = uc_vm_stack_peek(vm, 0);
    if ucv_type(obj) != 6 || ucv_object_length(obj) != 3 || ucv_type(tick) != 1 {
        return None;
    }
    let field = |k: &CStr| ucv_object_get(obj, k.as_ptr(), null_mut());
    let mut group = field(c"group");
    let mut reason = field(c"reason");
    let code = field(c"code");
    if ucv_type(group) != 3 || ucv_type(reason) != 3 || ucv_type(code) != 1 {
        return None;
    }
    let (gl, rl) = (ucv_string_length(group), ucv_string_length(reason));
    if !(1..=8).contains(&gl) || !(1..=12).contains(&rl) {
        return None;
    }
    // Tiny strings can point into the local tagged value, never return these slices.
    let gp = _ucv_string_get(&mut group);
    let rp = _ucv_string_get(&mut reason);
    if gp.is_null() || rp.is_null() {
        return None;
    }
    // SAFETY: immutable string arguments stay rooted on the VM stack.
    // These local V slots (including tagged strings) outlive both slices.
    let g = core::slice::from_raw_parts(gp, gl);
    let r = core::slice::from_raw_parts(rp, rl);
    let k = KEYS
        .iter()
        .position(|&(i, s)| GROUPS[i].as_bytes() == g && s.as_bytes() == r)?;
    let n = ucv_int64_get(code);
    let t = ucv_int64_get(tick);
    if !(-32768..=65535).contains(&n) || (r == b"ok" && n != 0) || t < 0 {
        return None;
    }
    Some((k, n, t))
}

unsafe fn string(s: &str) -> V {
    ucv_string_new_length(s.as_ptr(), s.len())
}
unsafe fn put(o: V, k: &CStr, v: V) {
    // Only fresh objects and unique keys. Ownership moves into libucode.
    // Never return a partial snapshot if an insertion failed.
    if o.is_null() || v.is_null() || !ucv_object_add(o, k.as_ptr(), v) {
        abort();
    }
}
unsafe fn array<const L: usize>(vm: V, r: &Ring<L>) -> V {
    let a = ucv_array_new(vm);
    for i in 0..r.len {
        let f = r.items[(r.start + i) % L];
        let (g, reason) = KEYS[f.key];
        let obj = ucv_object_new(vm);
        for (key, n) in [
            (c"seq", f.seq),
            (c"last", f.last),
            (c"at", f.at),
            (c"end", f.end),
            (c"incident", f.incident),
        ] {
            put(obj, key, ucv_int64_new(n))
        }
        put(obj, c"group", string(GROUPS[g]));
        put(obj, c"reason", string(reason));
        put(obj, c"code", ucv_int64_new(f.code));
        put(obj, c"action", string(ACTIONS[f.action]));
        put(obj, c"repeat", ucv_int64_new(f.repeat));
        if a.is_null() || ucv_array_push(a, obj).is_null() {
            abort();
        }
    }
    a
}
unsafe fn report(vm: V, s: &Engine) -> V {
    let obj = ucv_object_new(vm);
    put(obj, c"schema", ucv_int64_new(1));
    put(obj, c"mode", string("observe"));
    for (key, n) in [
        (c"received", s.seq),
        (c"rejected", s.rejected),
        (c"critical", s.critical),
        (c"emitted", s.emitted),
        (c"merged", s.merged),
        (c"overwritten", s.overwritten),
        (c"pending", s.pending as i64),
    ] {
        put(obj, key, ucv_int64_new(n));
    }
    let counts = ucv_object_new(vm);
    for (i, &n) in s.counts.iter().enumerate() {
        if n == 0 {
            continue;
        }
        let (g, reason) = KEYS[i];
        let group = GROUPS[g];
        let mut name = [0u8; 22];
        name[..group.len()].copy_from_slice(group.as_bytes());
        name[group.len()] = b':';
        name[group.len() + 1..group.len() + 1 + reason.len()].copy_from_slice(reason.as_bytes());
        let key = CStr::from_bytes_until_nul(&name).expect("bounded counter key");
        put(counts, key, ucv_int64_new(n));
    }
    put(obj, c"counts", counts);
    put(obj, c"urgent", array(vm, &s.urgent));
    put(obj, c"history", array(vm, &s.normal));
    obj
}
struct Shared(UnsafeCell<Engine>);
// SAFETY: all access is serialized by BUSY, including callback reentry.
// The closure returns a VM value and cannot retain a Rust reference.
unsafe impl Sync for Shared {}
static STATE: Shared = Shared(UnsafeCell::new(Engine::new()));
static BUSY: AtomicBool = AtomicBool::new(false);
fn with_state(f: impl FnOnce(&mut Engine) -> V) -> V {
    if BUSY.swap(true, Ordering::Acquire) {
        return null_mut();
    }
    let value = f(unsafe { &mut *STATE.0.get() });
    BUSY.store(false, Ordering::Release);
    value
}
unsafe extern "C" fn observe(vm: V, n: usize) -> V {
    with_state(|s| {
        let event = if n == 2 { parse(vm) } else { None };
        ucv_int64_new(match event {
            Some((key, code, t)) => s.ingest(key, code, t),
            None => {
                s.rejected += 1;
                0
            }
        })
    })
}
unsafe extern "C" fn flush(_: V, _: usize) -> V {
    with_state(|s| {
        s.drain();
        null_mut()
    })
}
unsafe extern "C" fn status(vm: V, _: usize) -> V {
    with_state(|s| report(vm, s))
}
/// # Safety
/// Called only by the libucode loader with its live VM and fresh module scope.
#[no_mangle]
pub unsafe extern "C" fn uc_module_entry(_: V, scope: V) {
    for (name, f) in [
        (c"observe", observe as Callback),
        (c"flush", flush),
        (c"status", status),
    ] {
        put(scope, name, ucv_cfunction_new(name.as_ptr(), f))
    }
}
