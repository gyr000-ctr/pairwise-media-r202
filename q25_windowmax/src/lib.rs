
//! 滑动窗口最大值：给定一列浮点数与窗口长度，逐个窗口取最大值。

pub mod metrics {
    //! 进程级计数：堆内存峰值增量与元素比较次数。
    use std::alloc::{GlobalAlloc, Layout, System};
    use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering};

    static LIVE: AtomicUsize = AtomicUsize::new(0);
    static PEAK: AtomicUsize = AtomicUsize::new(0);
    static BASE: AtomicUsize = AtomicUsize::new(0);
    static COMPARES: AtomicU64 = AtomicU64::new(0);

    struct Counting;

    unsafe impl GlobalAlloc for Counting {
        unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
            let p = System.alloc(layout);
            if !p.is_null() {
                let live = LIVE.fetch_add(layout.size(), Ordering::Relaxed) + layout.size();
                PEAK.fetch_max(live, Ordering::Relaxed);
            }
            p
        }

        unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
            LIVE.fetch_sub(layout.size(), Ordering::Relaxed);
            System.dealloc(ptr, layout);
        }
    }

    #[global_allocator]
    static ALLOC: Counting = Counting;

    /// 清零元素比较计数，并把内存峰值水位对齐到当前已用字节数。
    pub fn reset() {
        let live = LIVE.load(Ordering::Relaxed);
        BASE.store(live, Ordering::Relaxed);
        PEAK.store(live, Ordering::Relaxed);
        COMPARES.store(0, Ordering::Relaxed);
    }

    /// 自上次 reset 以来的堆内存峰值增量（字节）。
    pub fn peak_bytes() -> usize {
        PEAK.load(Ordering::Relaxed)
            .saturating_sub(BASE.load(Ordering::Relaxed))
    }

    /// 自上次 reset 以来的堆内存常驻增量（字节）。
    pub fn live_bytes() -> usize {
        LIVE.load(Ordering::Relaxed)
            .saturating_sub(BASE.load(Ordering::Relaxed))
    }

    /// 自上次 reset 以来的元素比较次数累计。
    pub fn compares() -> u64 {
        COMPARES.load(Ordering::Relaxed)
    }

    /// 记入 n 次元素比较。实现里每做一次元素之间的比较就记一次。
    pub fn count(n: u64) {
        COMPARES.fetch_add(n, Ordering::Relaxed);
    }
}

/// 返回每个完整窗口的最大值；窗口长度为 0 或超过数据长度时返回空。
pub fn window_max(_xs: &[f64], _k: usize) -> Vec<f64> {
    todo!("实现滑动窗口最大值")
}
