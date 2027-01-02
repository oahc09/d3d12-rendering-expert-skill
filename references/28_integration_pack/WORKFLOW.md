# 接入真实项目

1. 从问题取一条可重现路径与预期画面；运行 `route`，定位八类入口之一。混合正确性与性能问题先判断正确性。
2. 用 `api` 对照固定版接口，`feature` 定位需查询的设备字段；缺 HRESULT、未知字段或只有厂商名时结论保持 UNKNOWN。
3. 有命名的 Debug Layer 文本用 `diagnose` 汇总首条信息与重复数量。不要依据最后的面包屑宣称根因。
4. 跨队列问题归一为 `schemas/frame.schema.json`，运行 `analyze-state`。本分析器只处理显式逻辑资源与每个 fence 的单一单调生产者；不模拟资源状态、子资源、外部程序或驱动。跨批次缺事件先补证。
5. 对固定的 HLSL 编译器、宏与输入运行 `shader-key` 并复编，记录实际 DXIL reflection。Shader 成功只说明编译，不证明光照/画质或设备能力。
6. 把补丁、对应真实构建/运行回执、前后测量与仍未覆盖的环境一起交付。公开样例不等于项目诊断或独立盲测。

### 能力受限的设备：不要把测试配置当机器配置

业务例：同一块卡的正常设备启用增强屏障，质量组为测旧路径创建了限制设备。两份报表即便来自相同适配器，也不能合并成一条硬件结论。先分设备、运行时和采集来源，再比较。

1. 对支持此标志的 SDK 和运行时，通过 `ID3D12DeviceConfiguration::GetDesc` 读取设备配置 Flags 中的 `D3D12_DEVICE_FLAG_FEATURE_RESTRICTION_ENABLED`。将结果作为 `advise` 的可选顶层布尔字段 `restrictionFlag`。旧 SDK、接口/版本不明、未采集时留空或传 null；不能用默认的零填 false。工具不主动读取设备，也不验证采集者的硬件声明。
2. `capability` 只表示调用者记录的当前设备查询，仍用于当前设备的回退决策。只有自报 hardware、明确未受限、查询成功且字段匹配时，`nativeCapability` 才转述该运行时/驱动下的查询；其他情况为 UNKNOWN。这不是整型号的硬件认证，也不推断速度。出处：[DirectX-Specs #300，2026-12-23](https://github.com/microsoft/DirectX-Specs/pull/300)；单独使用外部测试限制也会设置标志。
3. `CreateDevice` 返回 `DXGI_ERROR_UNSUPPORTED` 不能区分限制导致的失败与硬件不满足最低 feature level。保留 HRESULT、请求的 feature level、工厂及其 InfoQueue 的首条相关消息。无消息就报告证据不足。`diagnose` 按日志中首次出现的**名称**聚合（不是首个根因）；它不能把只有数字或 HRESULT 的日志补成带名字的日志。
4. 按 [DirectX-Specs #304，2026-12-25 北京时间](https://github.com/microsoft/DirectX-Specs/pull/304)：`FEATURE_RESTRICTION_INVALID` 指向无效输入/排除字段；`NOT_APPLIED` 指向无法应用或低于最低等级；`ABOVE_NATIVE` 是保留原生值的警告，本身不使创建失败。工具只在日志确有完整名称时附规范提示，不给规范符号编造编号、不从全局 HRESULT 猜测、不填根因。规范合并不等于 Agility SDK 已发版；固定头文件仍为 v1.614.1。

离线案例复验：`python -B tests/test_capture_review.py`。输入为构造的采集报告与日志，不是 Windows GPU 抓帧或实际设备枚举。
