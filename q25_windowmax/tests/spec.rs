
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

/// 基准：每个窗口从头重扫一遍。
fn baseline(xs: &[f64], k: usize) -> Vec<f64> {
    let n = xs.len();
    if k == 0 || k > n {
        return Vec::new();
    }
    let mut out = Vec::with_capacity(n - k + 1);
    for i in 0..=(n - k) {
        let mut m = xs[i];
        for j in (i + 1)..(i + k) {
            metrics::count(1);
            if xs[j] > m {
                m = xs[j];
            }
        }
        out.push(m);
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

#[test]
fn spec() {
    // 性质 1：多个规模与窗口下结果与重扫语义逐个相等
    for (n, k, span, seed) in [
        (1200usize, 7usize, 1000u64, 0x9021u64),
        (900, 64, 50_000, 0x21),
        (257, 257, 1_000_000, 0x7),
        (300, 1, 10, 0x99),
    ] {
        let xs = data(n, span, seed);
        assert_eq!(
            window_max(&xs, k),
            baseline(&xs, k),
            "n={} k={} 结果与重扫语义不一致",
            n,
            k
        );
    }

    // 性质 2：严格单调数据（窗口内始终取到同一端）
    let inc: Vec<f64> = (0..500).map(|i| i as f64).collect();
    let dec: Vec<f64> = (0..500).rev().map(|i| i as f64).collect();
    assert_eq!(window_max(&inc, 7), baseline(&inc, 7), "严格递增数据不对");
    assert_eq!(window_max(&dec, 40), baseline(&dec, 40), "严格递减数据不对");

    // 性质 3：边界（空数据、窗口非正、窗口长过数据、单点窗口）
    assert_eq!(window_max(&[], 3), Vec::<f64>::new());
    assert_eq!(window_max(&[1.0, 2.0], 0), Vec::<f64>::new());
    assert_eq!(window_max(&[1.0, 2.0], 3), Vec::<f64>::new());
    assert_eq!(window_max(&[5.0], 1), vec![5.0]);

    // 预算 1：除结果之外的峰值常驻不超过窗口长度个元素
    let (n, k) = (30_000usize, 1024usize);
    let xs = data(n, 1_000_000, 0x51ee);
    metrics::reset();
    let got = window_max(&xs, k);
    let peak = metrics::peak_bytes();
    let out_bytes = got.len() * std::mem::size_of::<f64>();
    assert_eq!(got, baseline(&xs, k), "预算用例的结果不对");
    assert!(
        peak.saturating_sub(out_bytes) <= k * std::mem::size_of::<f64>(),
        "除结果外峰值常驻 {} 字节，超过窗口长度 {} 个元素的 {} 字节",
        peak.saturating_sub(out_bytes),
        k,
        k * std::mem::size_of::<f64>()
    );

    // 预算 2：在基准数据上比逐窗重扫快 8 倍以上
    let base_ms = best_ms(3, || {
        let v = baseline(&xs, k);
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
        "OK windowmax base={:.3}ms mine={:.3}ms speedup={:.1}x peak_extra={}B",
        base_ms,
        my_ms,
        base_ms / my_ms,
        peak.saturating_sub(out_bytes)
    );
}
