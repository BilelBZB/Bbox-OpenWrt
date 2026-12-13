// SPDX-License-Identifier: GPL-2.0-only
// Test-only functions appended to a disposable copy. No service loads it.
unsafe extern "C" fn empty(_: V, _: usize) -> V {
    ucv_int64_new(1)
}
unsafe extern "C" fn locked(_: V, _: usize) -> V {
    with_state(|_| ucv_int64_new(1))
}
unsafe extern "C" fn parsed(vm: V, _: usize) -> V {
    with_state(|_| ucv_int64_new(core::hint::black_box(parse(vm)).is_some() as i64))
}
use core::sync::atomic::AtomicUsize;
static OBJECTS: AtomicUsize = AtomicUsize::new(0);
static ARRAYS: AtomicUsize = AtomicUsize::new(0);
static STRINGS: AtomicUsize = AtomicUsize::new(0);
static CALLS: AtomicUsize = AtomicUsize::new(0);
unsafe fn counted_object(vm: V) -> V {
    OBJECTS.fetch_add(1,Ordering::Relaxed);
    ucv_object_new(vm)
}
unsafe fn counted_array(vm: V) -> V {
    ARRAYS.fetch_add(1,Ordering::Relaxed);
    ucv_array_new(vm)
}
unsafe extern "C" fn counters(vm: V, _: usize) -> V {
    let a=ucv_array_new(vm);
    for counter in [&OBJECTS,&ARRAYS,&STRINGS,&CALLS] {
        ucv_array_push(a,ucv_int64_new(counter.swap(0,Ordering::Relaxed) as i64));
    }
    a
}
