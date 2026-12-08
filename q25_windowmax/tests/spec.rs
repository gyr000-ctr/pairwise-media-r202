
use q25_windowmax::{metrics, window_max};
use std::time::Instant;

fn rnd(seed: u64) -> impl FnMut() -> u64 {
    let mut s = seed | 1;
    move || {
        s ^= s << 13;
        s ^= s >> 7;
        s ^= s << 17;
        s
    }
}

fn data(n: usize, span: u64, seed: u64) -> Vec<f64> {
    let mut g = rnd(seed);
    (0..n).map(|_| (g() % span) as f64).collect()
}

/// 基准：每个窗口从头重扫一遍，并列时取窗口内首次出现的位置。
fn exact(xs: &[f64], k: usize) -> Vec<(usize, f64)> {
    let n = xs.len();
    if k == 0 || k > n {
        return Vec::new();
    }
    let mut out = Vec::with_capacity(n - k + 1);
    for i in 0..=(n - k) {
        let mut best = i;
        for j in (i + 1)..(i + k) {
            metrics::count(1);
            if xs[j] > xs[best] {
                best = j;
            }
        }
        out.push((best, xs[best]));
    }
    out
}

fn best_ms(reps: u32, mut f: impl FnMut()) -> f64 {
    let mut best = f64::MAX;
    for _ in 0..reps {
        let t0 = Instant::now();
        f();
        let ms = t0.elapsed().as_secs_f64() * 1e3;
        if ms < best {
            best = ms;
        }
    }
    best
}

/// 只报第一个不一致的窗口，避免把整段结果打进日志。
fn agree(tag: &str, got: &[(usize, f64)], want: &[(usize, f64)]) {
    if got.len() != want.len() {
        panic!("{} 给出 {} 个窗口，期望 {} 个", tag, got.len(), want.len());
    }
    if let Some((i, (a, b))) = got
        .iter()
        .zip(want.iter())
        .enumerate()
        .find(|(_, (a, b))| a != b)
    {
        panic!("{} 第 {} 个窗口是 {:?}，期望 {:?}", tag, i, a, b);
    }
}

/// 一档窗口长度的全部验收：值、并列靠前下标、进出次数、额外内存。
fn tier(tag: &str, xs: &[f64], k: usize, mem_budget: bool, count_lower: bool) {
    let n = xs.len();
    let want = exact(xs, k);
    metrics::reset();
    let got = window_max(xs, k);
    let peak = metrics::peak_bytes();
    let mv = metrics::moves();
    let out_bytes = got.len() * std::mem::size_of::<(usize, f64)>();
    let extra = peak.saturating_sub(out_bytes);
    agree(tag, &got, &want);
    assert!(
        mv <= 2 * n as u64 + 4,
        "{} 元素进出候选集合记入 {} 次，超过元素数的 2 倍",
        tag,
        mv
    );
    if count_lower {
        assert!(mv >= n as u64, "{} 只记入 {} 次进出，少于元素数", tag, mv);
    }
    if mem_budget {
        let limit = (k / 4) * std::mem::size_of::<f64>();
        assert!(
            extra <= limit,
            "{} 除结果外峰值额外内存 {} 字节，超过窗口长度四分之一的 {} 字节",
            tag,
            extra,
            limit
        );
    }
    println!("tier={} n={} k={} peak_extra={}B moves={}", tag, n, k, extra, mv);
}

#[test]
fn spec() {
    // 性质 1：四档窗口长度必须同时达标（内存预算在窗口 1024 与整段两档上量）
    tier("k1", &data(2048, 10, 0x99), 1, false, false);
    tier("k16", &data(9000, 1000, 0x3d), 16, false, true);
    tier("k1024", &data(30_000, 1_000_000, 0x51ee), 1024, true, true);
    tier("kfull", &data(4096, 100_000, 0x7), 4096, true, true);

    // 性质 2：窗口里大量并列最大值时，必须取窗口内靠前的那个
    tier("ties", &data(1500, 3, 0x11), 64, false, true);

    // 性质 3：严格单调数据（候选队列会一路排到窗口长度）
    let inc: Vec<f64> = (0..1200).map(|i| i as f64).collect();
    let dec: Vec<f64> = (0..1200).rev().map(|i| i as f64).collect();
    agree("inc", &window_max(&inc, 64), &exact(&inc, 64));
    agree("dec", &window_max(&dec, 64), &exact(&dec, 64));

    // 性质 4：边界（空数据、窗口非正、窗口长过数据、单点窗口）
    assert_eq!(window_max(&[], 3), Vec::<(usize, f64)>::new());
    assert_eq!(window_max(&[1.0, 2.0], 0), Vec::<(usize, f64)>::new());
    assert_eq!(window_max(&[1.0, 2.0], 3), Vec::<(usize, f64)>::new());
    assert_eq!(window_max(&[5.0], 1), vec![(0usize, 5.0)]);

    // 预算：在主基准上比逐窗重扫快 8 倍以上
    let xs = data(30_000, 1_000_000, 0x51ee);
    let k = 1024usize;
    let base_ms = best_ms(3, || {
        let v = exact(&xs, k);
        std::hint::black_box(&v);
    });
    let my_ms = best_ms(3, || {
        let v = window_max(&xs, k);
        std::hint::black_box(&v);
    });
    assert!(
        my_ms * 8.0 <= base_ms,
        "耗时 {:.3}ms 未比基准 {:.3}ms 快 8 倍",
        my_ms,
        base_ms
    );

    println!(
        "OK windowmax base={:.3}ms mine={:.3}ms speedup={:.1}x",
        base_ms,
        my_ms,
        base_ms / my_ms
    );
}
