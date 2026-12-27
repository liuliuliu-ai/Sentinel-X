# Sentinel-X Edge Runtime

当前软件阶段为 SW-R0.2，重点是建立可验证的系统骨架，而不是提前绑定摄像头或模型。

## 已实现

- YAML 单一来源的 CAN-FD 协议生成。
- 视觉、热、烟雾、气体和声音的质量加权融合。
- 时序平滑、跨模态一致性加分和可解释证据输出。
- SELF_TEST、NORMAL、SUSPECT、ALARM、EMERGENCY、RECOVERY、DEGRADED、FAULT 状态机。
- 正常、屏幕火焰、真实火灾、AI 失联和传感器故障模拟场景。
- FastAPI 健康、系统、风险评估、场景模拟和运行时复位接口。
- `python-can` 虚拟/真实总线统一服务，支持 200 ms 心跳、MCU 状态、动作提案和动作结果。
- CAN-FD DLC 自动补零与协议长度裁剪，17 字节应用帧可正确映射为 20 字节总线帧。

## API

```text
GET  /health
GET  /v1/system
GET  /v1/scenarios
POST /v1/simulation/{scenario}
POST /v1/risk/evaluate
POST /v1/runtime/reset
```

示例：

```powershell
Invoke-RestMethod -Method Post `
  -Uri 'http://127.0.0.1:8000/v1/simulation/real_fire'
```

## 下一阶段

1. 把 CAN 服务接入 API 生命周期和 WebSocket 状态流。
2. 接入 RGB 采集服务和占位检测器接口。
3. 接收 STM32 的 THERMAL_FEATURE、ENV_FEATURE、DEVICE_HEALTH。
4. 增加事件数据库和环形视频缓存。
5. 用 USB-CAN 与实物 STM32 完成 bus-off、拔线和时延测试。

