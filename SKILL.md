---
name: d3d12-rendering-expert-skill
description: Diagnose, design and implement native Windows D3D12 rendering. Use for D3D12 concepts, API lookup, synchronization, debugging, profiling and migration. Not for pure Metal, WebGPU or Vulkan questions.
---

# D3D12 渲染入口

1. 先运行 `python tools/d3d12.py route "用户问题"`，读取返回的文档段落。不能定位锚点时读整个文件。无 CLI 时使用 [入口表](references/00_expert_entry/index.md)。
2. 必须先处理正确性，再讨论性能；锁定声明不等于设备能力，WARP 不等于物理 GPU，未经运行的检查不得标作通过。
3. 查询接口时运行 `python tools/d3d12.py api NAME`。未收录的信息报告 UNKNOWN，不编造 SDK 支持或官方 Message ID。
