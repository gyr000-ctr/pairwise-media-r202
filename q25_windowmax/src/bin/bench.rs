
//! 逐档打印：结果是否一致、加速比、峰值额外内存与进出次数。
//! 只有主基准（窗口 1024）有 8 倍要求；窗口为 1 或整段时基准本身就只有一趟，加速比接近 1。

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

fn main() {
    for (tag, n, k, span, seed, bound) in [
        ("k1024", 30_000usize, 1024usize, 1_000_000u64, 0x51eeu64, true),
        ("k16", 9000, 16, 1000, 0x3d, false),
        ("kfull", 4096, 4096, 100_000, 0x7, true),
        ("k1", 2048, 1, 10, 0x99, false),
        ("ties", 1500, 64, 3, 0x11, false),
    ] {
        let xs = data(n, span, seed);
        let want = exact(&xs, k);

        metrics::reset();
        let got = window_max(&xs, k);
        let peak = metrics::peak_bytes();
        let mv = metrics::moves();
        let out_bytes = got.len() * std::mem::size_of::<(usize, f64)>();

        let base_ms = best_ms(3, || {
            let v = exact(&xs, k);
            std::hint::black_box(&v);
        });
        let my_ms = best_ms(3, || {
            let v = window_max(&xs, k);
            std::hint::black_box(&v);
        });

        let limit = if bound {
            format!("{}B", (k / 4) * std::mem::size_of::<f64>())
        } else {
            "n/a".to_string()
        };
        // 只有「窗口远小于数据、且不止一个窗口」的档位，重扫基准才有可比性。
        let sp = if k > 1 && n - k + 1 > 1 {
            format!("{:.1}x", base_ms / my_ms)
        } else {
            "n/a".to_string()
        };
        println!(
            "tier={} n={} k={} agree={} base={:.3}ms mine={:.3}ms speedup={} \
             peak_extra={}B moves={} limit={}",
            tag,
            n,
            k,
            got == want,
            base_ms,
            my_ms,
            sp,
            peak.saturating_sub(out_bytes),
            mv,
            limit
        );
    }
}
