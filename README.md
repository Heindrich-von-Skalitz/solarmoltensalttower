# 熔盐核聚变戴森发电堆

> **完全 AI 制作声明：本模组完全由 AI 制作（包括设计、代码、文本、贴图与预览图）。介意勿下。**

适用于 **RimWorld 1.7**。

- 模组版本：**1.9.1**
- 包名：`eruth.solarmoltensalttower`
- 强制前置：**Harmony**（`brrainz.harmony`）
- 许可证：**MITNC-1.0（MIT + NO CLAUDE）**，禁止 Anthropic 及其关联方使用；详见 [LICENSE](LICENSE)
- 实测版本：RimWorld **1.7.5041 rev1065**

![熔盐核聚变戴森发电堆预览](About/Preview.png)

> v1.9.1 重绘预览图：删除旧 64 阶、13×13 占地、2500 钢/太阳能科技/Dubs 水需求等过期文案，改为现行 1 MW、0–1000 K 温差、250 K 起发电、核聚变/先进外燃热机/干式沙漠部署。预览图不写算法说明。

## 名称与设定

- 简称：**熔盐核聚变戴森发电堆**
- 简介中的详细名：**熔盐核聚变戴森发电堆（熔盐太阳能电站）**
- 由斯卡里茨海因里希工业集团设计；正式型号 **114.514 型**。集团授权环世界殖民者建造使用。
- 建筑底图型号牌为两行 `114` / `514`；缩略图左上角有 `1.7` 角标。
- 游戏内简介采用核聚变驱动、先进外燃热机、全干式沙漠部署与逼近卡诺循环的“工科论文”设定，并列出温度微分方程、具体参数。预览图不写算法说明。

## 热力学与查表（v1.5.0）

| 项目 | 数值 / 行为 |
| --- | --- |
| 电网储能 | **0**：没有 `CompPowerBattery` |
| 输出 | 由 numpy 生成的 **0–1000 K 温差→功率表**查表：≤250 K 为 **0 W**；>250 K 线性上升，1000 K 为 1,000,000 W；旧的 50% 阈值已取消 |
| 温差 | **0 K（冷态）到 1000 K（满功率）**，忽略环境温度；由热力学效率线性映射 |
| 温度方程 | `dT/dt = k_h · S · (T_res − T) − k_c · T`；`k_h=3.0 d⁻¹`，`k_c=0.5 d⁻¹`，`T_res=1200 K`。`S` 为即时太阳光强分率（0–1），`t` 以天计 |
| 离线求解 | Python 3.12 + NumPy 用 **RK4**、`h=1/240000 d`，每次 tick 4 个子步；预制 **1001×101** 二进制表 `Source/Data/thermal_rk4_lookup.bin`（404,420 字节，含头） |
| 运行方式 | 只按整数温差与太阳百分比查询二进制表；**不在游戏里实时求解微分方程** |
| 建造成本 | **2500 钢铁 + 250 零部件**；无石材需求、无材料分类（如仍有旧石块补丁残留，请删除旧文件夹后重装） |
| 视觉 | **64 张**热力学状态图 `SMST_S00` … `SMST_S63`，塔顶吸热器与左下热盐罐共用同一状态，无 8×8 映射 |
| 检查面板 | 显示 `当前功率: X kW · 当前温差: Y K` |
| 热力学曲线 | 按钮带 `T(t)` 图标，打开曲线窗口；功率（kW）与温差（K）共用 0–1000 K 归一化 Y 轴；每 **1000 游戏刻**取样一次，保存最近 **10 天**，过期样本清除 |
| 研究解锁 | 原版太阳能科技 `SolarPanels` |

功率数值表由 **Python 3.12 + NumPy** 生成：`Source/Data/thermal_power_table_0_1000K.csv` 是 1001 行（0…1000 K）的可读表；游戏运行时查 `Source/Code/ThermalLookup.cs` 中的 1001 项整数瓦特表。温度演化表同样由 NumPy 离线生成，运行时由 `ThermalRK4Table.cs` 读取二进制文件。

## 无用水需求与石焚器背包

- **没有用水需求**；`CompSMSTWaterReserve`、DBH 管道属性、`SMST_DBH_Water.xml` 补丁及相关联动均已删除。安装/启用 DBH 不会影响本塔。
- 在贵族衣物研究下方新增 **石焚器背包** 研究：`baseCost = 1`（1 科技点，斯卡里茨海因里希工业集团附赠）。研究坐标为 `researchViewX = 1.00`、`researchViewY = 5.60`，前置 `NobleApparel`。
- 新增可穿戴物品 **石焚器背包**：简介来自斯卡里茨海因里希工业集团与超级地球友好交流的经验，能稳定、智能地投送爆炸物穿越护盾。
- 穿戴后会出现带爆炸图标的 **引爆石焚器背包** 按钮；点击后在同一位置引爆 **100 枚反粒子弹头**。穿戴者死亡时也会自动引爆。制造配方在机械加工台解锁：20 钢铁、1 零部件、20 化学燃料。
- 原 `114/514` 底图、`About/Preview.png` 与所有本地化文本随此版本更新。

## R-2124“宪法”民主步枪（v1.7.0）

- 新增武器 **R-2124“宪法”**（`SMST_R2124Constitution`），民主宣传腔简介五语同步。
- 制作材料与原版 **栓动步枪** 相同：60 钢铁 + 3 工业零部件，WorkToMake 12000，Crafting 5，需 Gunsmithing 研究，在机械加工台制作；图标复用原版栓动步枪。
- 射速 **60 发/分钟**：0.5 秒瞄准 + 0.5 秒冷却 = 1.0 秒/发。
- 精度为原版栓动步枪的 **10 倍**：近距 6.5、中近 8.0、中距 9.0、远距 8.0。
- 伤害为原版 **18 × 10 = 180**（专用弹丸 `SMST_Bullet_R2124Constitution`）；射程为原版 **36.9 × 10 = 369**。

## 本地化

| 语言 | 目录 |
| --- | --- |
| 简体中文 | `Languages/ChineseSimplified` |
| 繁体中文 | `Languages/ChineseTraditional`（简体原文逐字转繁体，不做港台用语本地化） |
| 英语 | 基础 `Defs` + `Languages/English`（DefInjected 与 Keyed 均为英文） |
| 法语 | `Languages/French` |
| 德语 | `Languages/German` |
| 俄语 | `Languages/Russian` |

六种语言都覆盖塔、背包、研究、R-2124“宪法”、按钮与曲线窗口文本。

## 安装

1. 启用 Harmony。
2. 解压 `SolarMoltenSaltTower-1.9.1-RimWorld-1.7.zip`，将 `SolarMoltenSaltTower` 文件夹放入 RimWorld 的 `Mods` 目录。建议先删除旧文件夹再解压，避免旧文件残留。
3. 启用「熔盐核聚变戴森发电堆」。

## 手动测试实例记录

2026-12-26 在隔离的 RimWorld 1.7.5041 副本中启动（用户手动关闭，不自动结束）：

- 启用：Harmony、Core + 全部 DLC、**Character Editor 1.7.1**、**Dubs Bad Hygiene**、本模组与测试辅助。
- 初始研究完成：**太阳能板**、**深水井（DBH）**、**工业规模化（DBH）**。
- 生成 **10 名殖民者**，全员建造技能 **20**；生成 5000 钢铁、500 零部件、100 包装生存食品。
- 塔定义完全没有耗水/DBH 组件：无 `CompSMSTWaterReserve`、无 `DubsBadHygiene.CompProperties_Pipe`。
- 设置检查：**45 PASS / 0 FAIL**（[报告](docs/manual_test_setup_report_1.7.5041.txt)），含 NumPy 功率表边界、RK4 二进制表加载、无石材成本与 10 名建造 20 殖民者检查。按玩家要求，测试不再自动生成开局机械族袭击。
- 当前状态：测试实例已由玩家手动关闭（exit 0）；详细说明见 [docs/verification.md](docs/verification.md)。

## 文件结构

```text
SolarMoltenSaltTower/
├─ About/                  About.xml、Preview.png（1.7 角标）、ModIcon.png
├─ Assemblies/             SMST.dll
├─ Defs/                   Tower、Stoneburner backpack、Stoneburner research
├─ Languages/              English、ChineseSimplified、French、German、Russian
├─ Textures/               底图、64 张热力学状态图、背包图标、引爆按钮图标
├─ Source/                 程序化画图脚本与 C# 源码
├─ docs/                   手动测试报告、64 状态总览、验证说明
└─ README.md、CHANGELOG.md、LICENSE
```
