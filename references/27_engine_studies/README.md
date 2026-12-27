# 六个固定源码切片

只链接公开源码；保留原始仓库许可。本轮六个切片不能替代完整 30 个专题或其运行复验。

## 命令分配器回收

- [固定源码 mini:132–151](https://github.com/microsoft/DirectX-Graphics-Samples/blob/6cbc15a09be3cfda26a02791e9f9321ba5e62b4e/MiniEngine/Core/CommandContext.cpp#L132-L151) · [仓库许可](https://github.com/microsoft/DirectX-Graphics-Samples/blob/6cbc15a09be3cfda26a02791e9f9321ba5e62b4e/LICENSE)
- **观察：**MiniEngine 在 Finish 时先提交列表，再把返回的 Fence 与分配器及线性页的清理关联。
- **限制：**提交成功≠GPU执行完成；检查退休值属于哪一个队列。
- **验证建议：**测试：Direct 已前进但 Compute 未追上时，技能 lifetime 仍拒绝退休。

## 分配预算不是显存容量

- [固定源码 memory:8346–8351](https://github.com/GPUOpen-LibrariesAndSDKs/D3D12MemoryAllocator/blob/effc7adce42a12b4fec956826baaff19d7e26b19/src/D3D12MemAlloc.cpp#L8346-L8351) · [仓库许可](https://github.com/GPUOpen-LibrariesAndSDKs/D3D12MemoryAllocator/blob/effc7adce42a12b4fec956826baaff19d7e26b19/LICENSE.txt)
- **观察：**D3D12MA 的预算过滤用当前用量加请求量，与该堆属性的预算比较。
- **限制：**这只是是否在预算内，不是分配必定成功的承诺；不要用适配器总显存替代动态预算。
- **验证建议：**对比两次预算查询；暂缓非必要上传后仍需保留失败处理。

## 关闭列表前提交状态恢复

- [固定源码 nvrhi:321–334](https://github.com/NVIDIA-RTX/NVRHI/blob/648f745142a929a1a61c91799a3be1f6969bbcf8/src/d3d12/d3d12-commandlist.cpp#L321-L334) · [仓库许可](https://github.com/NVIDIA-RTX/NVRHI/blob/648f745142a929a1a61c91799a3be1f6969bbcf8/LICENSE.txt)
- **观察：**NVRHI 在 close 中先处理待恢复的初始状态，再提交屏障，最后关闭原生列表。
- **限制：**这是该封装的顺序，不能当成所有 D3D12 资源都自动恢复。
- **验证建议：**沿 Close 调用方检查资源状态历史；离线队列图仅证执行顺序，不验证屏障完整性。

## 资源绑定与状态转换是两回事

- [固定源码 diligent:466–484](https://github.com/DiligentGraphics/DiligentCore/blob/ab0a6e9b75b36e63bda103871cd5e983701ddd38/Graphics/GraphicsEngineD3D12/src/DeviceContextD3D12Impl.cpp#L466-L484) · [仓库许可](https://github.com/DiligentGraphics/DiligentCore/blob/ab0a6e9b75b36e63bda103871cd5e983701ddd38/License.txt)
- **观察：**Diligent 从绑定对象取得资源缓存、命令上下文与签名，并根据调用者的状态转换模式决定后续操作。
- **限制：**不要从 CommitShaderResources 的名字推断每次都转换；检查调用参数与实际分支。
- **验证建议：**在同一 pass 对比显式转换和由封装转换两种配置，分别记录责任边界。

## 上传收尾区分内存模型

- [固定源码 forge:3688–3701](https://github.com/ConfettiFX/The-Forge/blob/8c368427e83831b380bfd75a785f8a9d01d81e03/Common_3/Resources/ResourceLoader/ResourceLoader.cpp#L3688-L3701) · [仓库许可](https://github.com/ConfettiFX/The-Forge/blob/8c368427e83831b380bfd75a785f8a9d01d81e03/LICENSE)
- **观察：**The Forge 的 Buffer 更新结束路径先按映射标志处理 unmap，再根据 UMA 能力与描述符分类。
- **限制：**CPU 写入完毕不等于所有设备都能立即消费数据。
- **验证建议：**按实际内存模型核对 copy 队列交接，不能只在 UMA 机器做结论。

## 时域首帧显式初始化

- [固定源码 wicked:17637–17658](https://github.com/turanszkij/WickedEngine/blob/259128d7ac4451cf18bc42bb6149b53ac97bad21/WickedEngine/wiRenderer.cpp#L17637-L17658) · [仓库许可](https://github.com/turanszkij/WickedEngine/blob/259128d7ac4451cf18bc42bb6149b53ac97bad21/LICENSE.txt)
- **观察：**Wicked Engine 的时间抗锯齿区分 wire 模式及首帧，为历史纹理安排初始化路径。
- **限制：**有历史纹理对象并不等于其内容有效；第一帧、重新分辨率以及相机切换应分别验证。
- **验证建议：**记录逐帧画面、上次有效历史与失效原因；无真机基准时不声称画质通过。
