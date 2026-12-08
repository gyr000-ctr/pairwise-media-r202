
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

fn main() {
    for (n, k, span, seed) in [
        (30_000usize, 1024usize, 1_000_000u64, 0x51eeu64),
        (12_000, 97, 10_000, 0x3d),
    ] {
        let xs = data(n, span, seed);

        metrics::reset();
        let want = baseline(&xs, k);
        let base_compares = metrics::compares();
        let base_peak = metrics::peak_bytes();

        metrics::reset();
        let got = window_max(&xs, k);
        let my_compares = metrics::compares();
        let my_peak = metrics::peak_bytes();
        let out_bytes = got.len() * std::mem::size_of::<f64>();

        let base_ms = best_ms(3, || {
            let v = baseline(&xs, k);
            std::hint::black_box(&v);
        });
        let my_ms = best_ms(3, || {
            let v = window_max(&xs, k);
            std::hint::black_box(&v);
        });

        println!(
            "n={} k={} agree={} base={:.3}ms mine={:.3}ms speedup={:.1}x \
             compares={}/{} peak_extra={}B({} elems) baseline_peak={}B",
            n,
            k,
            got == want,
            base_ms,
            my_ms,
            base_ms / my_ms,
            my_compares,
            base_compares,
            my_peak.saturating_sub(out_bytes),
            my_peak.saturating_sub(out_bytes) / std::mem::size_of::<f64>(),
            base_peak
        );
    }
}
