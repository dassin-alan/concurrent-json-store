# Concurrent JSON Store

[嵌套写入、同步失败与进程退出](docs/engineering.md) · [CI](https://github.com/dassin-alan/concurrent-json-store/actions/workflows/ci.yml)

[English](README.md)

在多个线程之间共享一个 JsonStore 实例。CounterService 把读取、增量计算和保存放在同一临界区。

## 快速开始

在干净的 Python 3.12+ 虚拟环境中从仓库根目录运行。构建使用 setuptools，运行仅依赖标准库。

~~~sh
python -m pip install .
python examples/basic.py
python examples/concurrent_counter.py
python -m unittest discover -v
~~~

基础示例写入 10 次访问后重新打开文件。并发示例验证每次返回的计数。每次保存重写整个文档，多个实例和进程需要额外协调。测试含一万次落盘，慢速存储可能需要几分钟。

## 设计

[Consistency](docs/consistency.md) · [Failure recovery](docs/failure-recovery.md)

src/ 包含实现，examples/ 提供可执行示例，tests/ 保存回归测试。此快照整理自本地工程基准与修复代码。原包元数据保留 Benchmark 署名和 MIT 声明。本次未新增许可。

运行 `python examples/lock_scope.py`，比较先读再写丢失一次递增与共享实例原子更新的差异。跨进程写入需要额外协调。
