# Sentinel-X STM32G474 Firmware

当前固件阶段为 R0.2：

- 协议由 `protocol/messages.yaml` 自动生成 C 头文件。
- 已实现整数阈值和迟滞计数的安全状态机。
- 已接入 FDCAN1：PA11/PA12，500 kbit/s 仲裁、2 Mbit/s 数据段、BRS、标准 ID 白名单。
- 已实现 AI 心跳、600 ms 失联、三心跳恢复、动作提案 TTL/状态/互锁/重复校验和 `ACTION_RESULT`。
- 已建立 BSP 边界。当前仅把 PA5/LD2 作为状态指示，不会驱动尚未接线的风扇、水泵和舵机。
- `SAFETY_STATE` 每 20 ms 上报，安全状态机每 100 ms 更新。
- MLX90640、BME688、ADC 和真实执行输出仍是下一阶段驱动任务。

编译：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\check_env.ps1
```

烧录：

```powershell
$env:PLATFORMIO_CORE_DIR = "$env:LOCALAPPDATA\SentinelX\platformio"
& "$env:LOCALAPPDATA\SentinelX\venv\Scripts\platformio.exe" run -d .\firmware -t upload
```

烧录前确认连接的是 NUCLEO-G474RE；自研控制板需要重新核对上传协议、时钟和调试接口。
