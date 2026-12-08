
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

/// 基准：每一步从头重扫窗口，并列时保留靠前的位置。
fn exact(xs: &[f64], ks: &[usize]) -> Vec<(usize, f64)> {
    let n = xs.len();
    let steps = n.min(ks.len());
    let mut out = Vec::with_capacity(steps);
    for i in 0..steps {
        let k = ks[i];
        if k == 0 || k > n {
            return Vec::new();
        }
        let start = (i + 1).saturating_sub(k);
        let mut best = start;
        for j in (start + 1)..=i {
            if xs[j] > xs[best] {
                best = j;
            }
        }
        out.push((best, xs[best]));
    }
    out
}

/// 窗口长度恒定。
fn kconst(n: usize, k: usize) -> Vec<usize> {
    vec![k; n]
}

/// 窗口长度锯齿式上下（1 到 w 之间循环）。
fn ksaw(n: usize, w: usize) -> Vec<usize> {
    (0..n).map(|i| 1 + i % w).collect()
}

/// 窗口长度逐步递增到整段。
fn kinc(n: usize) -> Vec<usize> {
    (0..n).map(|i| (i + 1).min(n)).collect()
}

/// 窗口长度随机跳变。
fn krand(n: usize, seed: u64) -> Vec<usize> {
    let mut g = rnd(seed);
    (0..n).map(|_| 1 + (g() as usize) % n).collect()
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

/// 一档窗口长度分布的完整验收：逐项一致、进出次数、额外内存。
fn tier(tag: &str, xs: &[f64], ks: &[usize], mem_budget: bool) {
    let n = xs.len();
    let steps = n.min(ks.len());
    let kmax = ks.iter().copied().max().unwrap_or(0);
    let want = exact(xs, ks);
    metrics::reset();
    let got = window_max(xs, ks);
    let peak = metrics::peak_bytes();
    let mv = metrics::moves();
    let out_bytes = got.len() * std::mem::size_of::<(usize, f64)>();
    let extra = peak.saturating_sub(out_bytes);
    agree(tag, &got, &want);

    assert!(
        mv >= steps as u64,
        "{} 只记入 {} 次元素进出，少于步数 {}",
        tag,
        mv,
        steps
    );
    assert!(
        mv <= 2 * steps as u64 + 8,
        "{} 元素进出 {} 次，超过步数的两倍加 8（{}）",
        tag,
        mv,
        2 * steps + 8
    );
    if mem_budget {
        let limit = 2 * kmax * std::mem::size_of::<f64>();
        assert!(
            extra <= limit,
            "{} 除结果外峰值额外内存 {} 字节，超过最大窗口两倍的 {} 字节",
            tag,
            extra,
            limit
        );
    }
    println!(
        "tier={} n={} steps={} kmax={} peak_extra={}B moves={}",
        tag, n, steps, kmax, extra, mv
    );
}

#[test]
fn spec() {
    // 性质 1：四种窗口长度分布都要与逐窗重扫逐项一致，并守住进出次数与内存
    tier("k_const", &data(16_000, 1_000, 0x99), &kconst(16_000, 64), true);
    tier("k_saw", &data(30_000, 1_000_000, 0x51ee), &ksaw(30_000, 1024), true);
    tier("k_inc", &data(5_000, 100_000, 0x7), &kinc(5_000), true);
    tier("k_rand", &data(7_000, 100_000, 0xabcd), &krand(7_000, 0x1357), true);

    // 性质 2：窗口里大量并列最大值时，必须取窗口内靠前的那个
    tier("ties", &data(2_000, 3, 0x11), &ksaw(2_000, 257), false);

    // 性质 3：严格单调数据（窗口长度继续变化，候选会一路排到最大窗口）
    let inc: Vec<f64> = (0..1_500).map(|i| i as f64).collect();
    let dec: Vec<f64> = (0..1_500).rev().map(|i| i as f64).collect();
    let ks = ksaw(1_500, 512);
    agree("inc", &window_max(&inc, &ks), &exact(&inc, &ks));
    agree("dec", &window_max(&dec, &ks), &exact(&dec, &ks));

    // 性质 4：边界（空数据、空长度表、长度为 0、长度超过数据、单点、起点截到 0）
    assert_eq!(window_max(&[], &[1]), Vec::<(usize, f64)>::new());
    assert_eq!(
        window_max(&[1.0, 2.0], &[]),
        Vec::<(usize, f64)>::new()
    );
    assert_eq!(
        window_max(&[1.0, 2.0], &[0, 1]),
        Vec::<(usize, f64)>::new()
    );
    assert_eq!(
        window_max(&[1.0, 2.0], &[3, 1]),
        Vec::<(usize, f64)>::new()
    );
    assert_eq!(window_max(&[5.0], &[1]), vec![(0usize, 5.0)]);
    assert_eq!(
        window_max(&[5.0, 1.0, 2.0], &[3, 1, 2]),
        vec![(0usize, 5.0), (1usize, 1.0), (2usize, 2.0)]
    );

    // 性质 5：相对逐步重扫的加速（重扫的总代价随窗口长度超线性增长）
    let xs = data(30_000, 1_000_000, 0x51ee);
    let ks = ksaw(30_000, 1024);
    let base_ms = best_ms(3, || {
        let v = exact(&xs, &ks);
        std::hint::black_box(&v);
    });
    let my_ms = best_ms(3, || {
        let v = window_max(&xs, &ks);
        std::hint::black_box(&v);
    });
    assert!(
        my_ms * 8.0 <= base_ms,
        "耗时 {:.3}ms 未比逐步重扫的 {:.3}ms 快 8 倍",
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
