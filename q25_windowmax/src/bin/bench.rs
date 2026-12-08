
//! 逐档打印：结果是否一致、加速比、峰值额外内存、元素进出次数与内存上限。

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

/// 基准：每一步从头重扫窗口。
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

fn main() {
    let cases: Vec<(&str, Vec<f64>, Vec<usize>)> = vec![
        (
            "k_const",
            data(16_000, 1_000, 0x99),
            vec![64usize; 16_000],
        ),
        (
            "k_saw",
            data(30_000, 1_000_000, 0x51ee),
            (0..30_000).map(|i| 1 + i % 1024).collect(),
        ),
        (
            "k_inc",
            data(5_000, 100_000, 0x7),
            (0..5_000).map(|i| i + 1).collect(),
        ),
        (
            "k_rand",
            data(7_000, 100_000, 0xabcd),
            {
                let mut g = rnd(0x1357);
                (0..7_000).map(|_| 1 + (g() as usize) % 7_000).collect()
            },
        ),
        (
            "ties",
            data(2_000, 3, 0x11),
            (0..2_000).map(|i| 1 + i % 257).collect(),
        ),
    ];

    for (tag, xs, ks) in cases {
        let n = xs.len();
        let kmax = ks.iter().copied().max().unwrap_or(0);
        let want = exact(&xs, &ks);

        metrics::reset();
        let got = window_max(&xs, &ks);
        let peak = metrics::peak_bytes();
        let mv = metrics::moves();
        let out_bytes = got.len() * std::mem::size_of::<(usize, f64)>();
        let extra = peak.saturating_sub(out_bytes);

        let base_ms = best_ms(3, || {
            let v = exact(&xs, &ks);
            std::hint::black_box(&v);
        });
        let my_ms = best_ms(3, || {
            let v = window_max(&xs, &ks);
            std::hint::black_box(&v);
        });
        let limit = 2 * kmax * std::mem::size_of::<f64>();

        println!(
            "tier={} n={} kmax={} agree={} base={:.3}ms mine={:.3}ms speedup={:.1}x \
             peak_extra={}B moves={} limit={}B",
            tag,
            n,
            kmax,
            got == want,
            base_ms,
            my_ms,
            base_ms / my_ms,
            extra,
            mv,
            limit
        );
    }
}
