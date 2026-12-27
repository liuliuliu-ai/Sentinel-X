# 智哨 Sentinel-X

面向 2026 年 AIoT 嵌入式系统创新竞赛的工程方案。作品定位为“事件驱动、多模态、会主动复核的边缘安全哨兵”，覆盖智能校园、实验室、仓储和小型工业现场。

## 核心交付物

- [开发环境与启动说明](docs/00_开发环境.md)
- [完整设计方案](docs/01_智哨_Sentinel-X_完整设计方案.md)
- [创新点与答辩策略](docs/02_创新点与答辩策略.md)
- [接口与通信协议](docs/03_接口与通信协议.md)
- [实施排期与任务分工](docs/04_实施排期与任务分工.md)
- [24 小时应急提交路线](docs/05_24小时应急提交路线.md)
- [软硬件协同详细设计](docs/06_软硬件协同详细设计.md)
- [控制板硬件设计包](hardware/design/01_硬件总体设计.md)
- [CAN-FD 位时序与联调规范](hardware/design/09_CANFD位时序与联调.md)
- [BOM 与选型](hardware/BOM.csv)
- [系统验收矩阵](tests/acceptance_matrix.csv)
- [权威器件资料索引](crawled_data/sources.json)
- [方案质量审计报告](paper_output/qa/evidence_gate_report.md)

## 一句话演示

系统先由低功耗 MCU 持续监听环境异常；出现可疑声音、气体突变或温升后，唤醒边缘 AI，云台主动对准风险区域，用可见光、热成像和环境传感器交叉复核，并在本地完成声光告警、联动控制和证据留存。

## 快速验收

在 PowerShell 中运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\validate_solution.ps1
```

该脚本检查关键文件、方案章节、JSON/CSV 格式、占位符和交付完整性。

## 开发环境

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\bootstrap_env.ps1
```

完成后启动边缘 API：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_edge.ps1
```
