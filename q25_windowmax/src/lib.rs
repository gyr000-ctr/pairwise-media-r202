
//! 逐步变长的窗口最大值：每一步给一个窗口长度，给出该窗口的最大值及其首次出现位置。

pub mod metrics {
    //! 进程级计数：堆内存峰值增量、元素比较次数与元素进出候选结构的次数。
    use std::alloc::{GlobalAlloc, Layout, System};
    use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering};

    static LIVE: AtomicUsize = AtomicUsize::new(0);
    static PEAK: AtomicUsize = AtomicUsize::new(0);
    static BASE: AtomicUsize = AtomicUsize::new(0);
    static COMPARES: AtomicU64 = AtomicU64::new(0);
    static MOVES: AtomicU64 = AtomicU64::new(0);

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

    /// 清零全部计数，并把内存峰值水位对齐到当前已用字节数。
    pub fn reset() {
        let live = LIVE.load(Ordering::Relaxed);
        BASE.store(live, Ordering::Relaxed);
        PEAK.store(live, Ordering::Relaxed);
        COMPARES.store(0, Ordering::Relaxed);
        MOVES.store(0, Ordering::Relaxed);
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

    /// 记入 n 次「元素进入或离开候选结构」。每发生一次就记一次。
    pub fn moved(n: u64) {
        MOVES.fetch_add(n, Ordering::Relaxed);
    }

    /// 自上次 reset 以来元素进出候选结构的次数累计。
    pub fn moves() -> u64 {
        MOVES.load(Ordering::Relaxed)
    }
}

/// 返回每一步窗口的最大值与该最大值在窗口内首次出现的位置（相对整个序列的下标）。
///
/// `ks[i]` 是第 i 步的窗口长度；第 i 步的窗口为 `[start, i]`，起点早于数据开头时
/// 截到 0。`ks` 比 `xs` 长时只处理前 `xs.len()` 步；`xs` 为空、`ks` 为空、或任一步
/// 长度不在 `1..=xs.len()` 内时返回空。并列最大值取窗口内靠前的下标。
pub fn window_max(xs: &[f64], ks: &[usize]) -> Vec<(usize, f64)> {
    let n = xs.len();
    let steps = n.min(ks.len());
    if steps == 0 {
        return Vec::new();
    }
    // 任何一步长度越界都整体返回空，先校验再分配。
    if ks[..steps].iter().any(|&k| k == 0 || k > n) {
        return Vec::new();
    }
    let kmax = ks[..steps].iter().copied().max().unwrap_or(0);

    // NaN 让 f64 的 `>` 不再构成全序，单调栈的前提不成立；此时退回逐窗重扫，
    // 保证仍与参考实现的比较语义逐项一致（正常浮点数据不会走到这里）。
    if xs[..steps].iter().any(|v| v.is_nan()) {
        return rescan(xs, ks, steps);
    }

    // 单调双端队列：队列中下标递增、值非增。下标 j 还在队列里，说明 (j, i] 中
    // 没有严格比 xs[j] 大的元素；于是窗口 [left, i] 的最大值就是队列里第一个
    // 下标 >= left 的候选——值最大，且并列时下标最靠前（相等不弹旧候选）。
    //
    // 窗口左端随长度变化可左可右，候选不能因为暂时离开窗口就丢弃。只有两种
    // 淘汰是永久的：被后面严格更大的元素压制（尾部弹出），或下标小于
    // i+1-kmax——之后任何窗口的左端都不会再 ≤ 它（头部弹出，位置被后续
    // push_back 复用，队列容量恒为 kmax+1）。
    // 每个元素至多入队一次、出队一次，总进出次数 ≤ 2*steps。
    use std::collections::VecDeque;
    let mut out = Vec::with_capacity(steps);
    let mut dq: VecDeque<usize> = VecDeque::with_capacity(kmax + 1);
    let mut moves = 0u64;
    let mut compares = 0u64;

    for i in 0..steps {
        let x = xs[i];
        // 入队：只有严格更大的新元素才淘汰尾部候选；相等（以及不满足 `>` 的
        // 情况）一律保留靠前的下标，与逐窗重扫的并列规则一致。
        while let Some(&back) = dq.back() {
            compares += 1;
            if !(x > xs[back]) {
                break;
            }
            dq.pop_back();
            moves += 1;
        }
        dq.push_back(i);
        moves += 1;

        // 第 j 步（j >= i）的窗口左端 >= j+1-kmax >= i+1-kmax，故更小的下标已死。
        let stale = (i + 1).saturating_sub(kmax);
        while let Some(&front) = dq.front() {
            if front >= stale {
                break;
            }
            dq.pop_front();
            moves += 1;
        }

        // 队列中下标递增；在下标 >= left 的前缀里取第一个。
        let left = (i + 1).saturating_sub(ks[i]);
        let (f, b) = dq.as_slices();
        let j = f.partition_point(|&j| j < left);
        let pos = if j == f.len() {
            f.len() + b.partition_point(|&j| j < left)
        } else {
            j
        };
        let best = dq[pos];
        out.push((best, xs[best]));
    }

    metrics::count(compares);
    metrics::moved(moves);
    out
}

/// 逐窗重扫的保守实现，只在数据含 NaN 时作为退路；每步只保留一个候选，
/// 因此每步计一次进出，仍守住「至多 2 倍步数加 8」的预算。
fn rescan(xs: &[f64], ks: &[usize], steps: usize) -> Vec<(usize, f64)> {
    let mut out = Vec::with_capacity(steps);
    let mut compares = 0u64;
    for i in 0..steps {
        let start = (i + 1).saturating_sub(ks[i]);
        let mut best = start;
        for j in (start + 1)..=i {
            compares += 1;
            if xs[j] > xs[best] {
                best = j;
            }
        }
        out.push((best, xs[best]));
    }
    metrics::count(compares);
    metrics::moved(steps as u64);
    out
}
