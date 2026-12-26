# 验证说明（v1.9.1）

## 隔离副本设置检查

在从本机复制的 RimWorld **1.7.5041 rev1065** 便携副本中启动。启用 Harmony、Core + 五个 DLC、Character Editor 1.7.1、DBH（仅作为无关背景模组保留）、本模组与 `SMSTLiveTest`；游戏语言为简体中文。

测试辅助设置：

- 初始完成 **SolarPanels**、**DeepWells（DBH）**、**LargeWaterPumps（DBH）**。
- 生成 **10 名**殖民者，全员建造 **20**。
- 生成 **5000 钢铁、500 零部件、100 包装生存食品**。
- 设置完成后 1200 刻恢复一次开局机械族边缘袭击。

设置报告：**45 PASS / 0 FAIL**，见 [manual_test_setup_report_1.7.5041.txt](manual_test_setup_report_1.7.5041.txt)。

检查要点：

- 塔核心组件 4 个；无 `CompPowerBattery`、无 `CompSMSTWaterReserve`，也无 `DubsBadHygiene.CompProperties_Pipe`（无用水、无 DBH 联动）。
- 无石材需求、无材料分类：没有 `stuffCategories` 或 `costStuffCount`；固定成本为 Steel 2500 + ComponentIndustrial 250。
- `ThermalRK4Table` 参数：`k_h=3/day`、`k_c=0.5/day`、`T_res=1200 K`、4 个 RK4 子步/tick；二进制表成功加载，0 K/100% 阳光修正为 +0.059998 K/tick，500 K/0% 阳光修正为 −0.00416665 K/tick。
- 温差 0..1000 K；功率查表：250 K=0 W、251 K=1333 W、1000 K=1,000,000 W（旧 50% 阈值已删除）。
- 64 张 `SMST_S00`…`SMST_S63` 全部加载；石焚器背包研究与物品、引爆组件存在。

## v1.5.0 实现

- 按玩家要求删除石块需求与材料分类，恢复为 2500 钢铁 + 250 零部件即可建造；不再有 `SMST_MoltenSaltChunk` 或原石块补丁。
- 温度 ODE：`dT/dt = k_h·S·(T_res−T) − k_c·T`，`k_h=3.0 d⁻¹`、`k_c=0.5 d⁻¹`、`T_res=1200 K`，`T` 截断于 0–1000 K；`S` 为即时太阳光强，时间以天计。
- **离线 RK4 查表**：Python 3.12 + NumPy（numpy 2.3.5），`h=1/240000 d`、每 tick 4 个 RK4 子步，生成 1001×101 float32 二进制表 `Source/Data/thermal_rk4_lookup.bin`（404,420 字节）。运行时 `ThermalRK4Table.DeltaKelvinPerTick` 按整数 K 和太阳百分比读取增量；不再实时计算伸展指数或微分方程。
- 功率表 `Source/Data/thermal_power_table_0_1000K.csv` 由 NumPy 生成；运行时用 `ThermalLookup.PowerWattsAt` 查表。
- 游戏内与 About 简介已重写：核聚变驱动、先进外燃热机、干式无冷却水、沙漠可部署、卡诺效率 `η_C=1−T_L/T_H=75.0%`、实测循环热效率 71.6%（剧情夸大），并列出微分方程、参数、RK4/二进制查表；五语同步。
- 石焚器背包、64 张状态贴图、T(t) 曲线、开尔文温差显示均保留。

## 边界

- 本报告记录实际游戏启动设置检查和表值边界检查；完整手动试玩由玩家进行。
- 测试实例在启动检查后保持运行，由玩家手动关闭（exit 0）；未在真实 `Mods` 上安装。

## v1.7.0

- 新增 R-2124“宪法”步枪：原版栓动步枪材料（60 钢铁 + 3 工业零部件、12000 工作量、Crafting 5、Gunsmithing）；射速 0.5 秒瞄准 + 0.5 秒冷却 = 60 发/分钟；四档精度 6.5/8.0/9.0/8.0（原版 ×10）；弹丸 `SMST_Bullet_R2124Constitution` 伤害 180（原版 18 ×10）；射程 369（原版 36.9 ×10）；五语民主文案。
- 测试辅助恢复 1200 刻后生成一次机械族开局袭击。

## v1.7.1

- `LICENSE` 改为 **MIT + NO CLAUDE License (MITNC-1.0)**，SPDX: `LicenseRef-MITNC-1.0`，版权方 ERuth；保留 MIT 式许可，但 Anthropic, PBC 及其关联方、代表其行事的代理及其自动化系统均不属于被许可方，禁止向其再许可或转交作品。

## v1.8.0

- 新增 `Languages/ChineseTraditional` 繁体中文五份文件：由简体中文原文逐字转换为繁体，不做港台词条/用语本地化；六个语言目录现在均覆盖塔、背包、研究、R-2124“宪法”与界面文本。

## v1.9.0

- 重构 `About/Preview.png`：删除 64 阶/热力学储能状态、13×13 占地、2500 钢/太阳能科技/Dubs 5000 L 水、旧升降时间及英文脚注，重画为 1 MW、0–1000 K 温差、250–1000 K 功率曲线与核聚变/先进外燃热机/干式沙漠部署/离线 RK4 查表预览。

## v1.9.1

- 从 `About/Preview.png` 中删除“离线 RK4 预计算 · 运行时只查表，不实时解微分方程”一行，重绘预览。
