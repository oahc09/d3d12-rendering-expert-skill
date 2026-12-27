# D3D12 Rendering Expert Skill

Windows 原生渲染工程助手。当前为 **开发候选**，未完成 Windows 或真机验收。离线接口使用 Python ≥3.9，仅标准库。

```sh
python tools/d3d12.py validate
python tools/d3d12.py route "异步 Bloom 花屏"
python tools/d3d12.py api ID3D12CommandQueue
python tools/d3d12.py doctor
```

八类路由、锁定来源及独立回归分别见 `registry/` 和[测试仓](https://github.com/oahc09/d3d12-rendering-expert-skill-tests)。
