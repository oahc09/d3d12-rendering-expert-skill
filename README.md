# D3D12 Rendering Expert Skill

Windows 原生渲染工程助手。当前为 **开发候选**，未完成 Windows 或真机验收。离线接口使用 Python ≥3.9，仅标准库。

```sh
python tools/d3d12.py validate
python tools/d3d12.py route "异步 Bloom 花屏"
python tools/d3d12.py api ID3D12CommandQueue
python tools/d3d12.py doctor
```

八类路由、锁定来源及独立回归分别见 `registry/` 和[测试仓](https://github.com/oahc09/d3d12-rendering-expert-skill-tests)。

`analyze-state TRACE.json` 离线检查显式逻辑资源的跨队列顺序（单调单生产者 Fence、同队列执行顺序、传递依赖）；不推断子资源状态、硬件执行或同步开销。`verify-header /path/to/d3d12.h` 可对已下载的锁定源文件逐条复核声明及 Git blob。两个命令均不联网。

`feature EnhancedBarriers` 返回实际所需的功能查询与降级策略，不猜运行机器结果。`diagnose FILE` 解析带名字的 Debug Layer 消息，只汇总出现次数与已登记的官方编号，不从片段推断根因。完整验证两份上游头文件：`python tools/d3d12.py verify-header d3d12.h --layers d3d12sdklayers.h`。

`shader-key BUILD.json` 对本地 HLSL、递归字面 `#include`、有序宏与编译选项生成稳定缓存键。该子集不解析宏展开的 include，遇到此类输入返回错误，而不是复用旧缓存。

普通帧事件示例协议见 `schemas/frame.schema.json`。`rules/hard-rules.json` 的 `LOCAL-D3D-*` 是技能内部规则，不能当成 Microsoft 官方消息 ID。`schemas/receipt.schema.json` 将静态、CLI、Shader 编译、WARP 和硬件分别记录。

`advise profile.json` 只根据调用者记录的 `CheckFeatureSupport` 查询结果区分 SUPPORTED / UNSUPPORTED / UNKNOWN。`compare-perf pairs.json` 要求匹配场景、分辨率、画质、队列时钟、运行时、驱动、构建和双向顺序；仅返回描述性配对比，不凭夹具宣称优化成功。

`render-graph GRAPH.json` 对显式资源版本做依赖排序、剔除无用 Pass、保留副作用、列出跨队列交接；不自动启用别名。`lifetime TRACE.json` 仅在对象所有已登记的最后使用 Fence 都证实完成时返回 RETIRED，证据不全时返回 UNKNOWN。

当前阶段请看 [验收边界](docs/status.md)。

`study mini|memory|nvrhi|diligent|forge|wicked` 定位六个成熟项目的源码切片，返回锁定 commit、文件、行号和许可信息。[源码解读](references/27_engine_studies/README.md) 将直接观察、适用限制和需要复验的部分分开。

`trace-barriers TRACE.json` 按资源与显式子资源编号重放转换。Legacy 支持分离 BEGIN/END；Enhanced 只跟踪布局连续性，不把 Sync/Access 视为持久状态。原生 Enhanced SYNC_SPLIT 在本版报告 UNKNOWN。输出 CONSISTENT 只代表已声明前后状态吻合，不验证组合是否合法，也不推断隐式提升/衰减或缺失的初始状态。

受限制的测试设备与原生能力不可混用：`advise` 分开报告当前设备查询及其能否代表未受限设备；`diagnose` 按日志首次出现顺序汇总符号，将规范提示与已锁定 SDK 的编号分开。[采集格式、案例及规范依据](references/28_integration_pack/WORKFLOW.md#能力受限的设备不要把测试配置当机器配置)。
