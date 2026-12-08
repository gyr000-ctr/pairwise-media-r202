# q25_windowmax

## 现象与目标

同一份滑动窗口最大值统计，现场实现每次都把窗口重扫一遍：窗口越长越慢，数据到几万、窗口上千时单次要好几十毫秒，窗口长度为 1 和窗口长过数据这类边界还容易错位。要求结果与重扫语义逐项一致；在基准数据上耗时至少快 8 倍；除结果之外的额外常驻内存不超过窗口长度个元素。

## 怎么跑

```bash
cd q25_windowmax && cargo test --release --offline -q
cd q25_windowmax && cargo run --release --offline --bin bench
```

- 所属领域：AI Infra 与底层算法
- 子方向：C/C++/Rust 极限性能优化
- 任务类型：功能开发
- 环境可复现等级：无外部依赖（离线）
