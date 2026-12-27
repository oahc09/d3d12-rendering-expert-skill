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
