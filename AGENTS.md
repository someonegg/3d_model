# 模型工作台

保存模型源码，构建预览和 3D 打印文件。网页支持浏览 STL、GLB/glTF、切换视角与变体，以及下载模型。

## 模型目录

各模型说明包含文件选择、实际尺寸、打印设置及检查结果。装配模型另有零件清单与装配步骤；展示用 GLB 不用于打印。

| 类别 | 模型说明 | 特点 |
| --- | --- | --- |
| 班徽 | [珠海九洲中学 2026 级 9 班班徽](models/jiuzhou-class-9/README.md) | 直径 100 mm，盘龙与海浪彩色浮雕 GLB |
| 班徽 | [珠海九洲中学 2026 级 9 班班徽 · FDM](models/jiuzhou-class-9-fdm/README.md) | 直径 120 mm，蓝红金白四色浮雕 3MF |
| 耗材叠层书签 | [江南石桥书签 · FDM](models/bookmark-jiangnan-bridge-fdm/README.md) | 45 × 150 mm，黑白山水 |
| 耗材叠层书签 | [牡丹鹦鹉书签 · FDM](models/bookmark-lovebird-fdm/README.md) | 45 × 150 mm，照片转绘 |
| 耗材叠层书签 | [珠海渔女书签 · FDM](models/bookmark-zhuhai-fisher-girl-fdm/README.md) | 45 × 150 mm，海景浮雕 |
| 游戏道具 | [猩红曼德尔砖](models/scarlet-mandelbrick/README.md) | 《三角洲行动》大红砖 II，彩色展示 GLB |
| 游戏道具 | [猩红曼德尔砖 · FDM](models/scarlet-mandelbrick-fdm/README.md) | 高 150 mm，中空仓、活动顶盖与三块透光面板，四色 3MF |
| 硬币浮雕 | [萨卡加维亚硬币](models/coin-sacagawea/README.md) | 直径 60 mm，半片与完整双面版本 |
| 硬币浮雕 | [萨卡加维亚硬币 · FDM](models/coin-sacagawea-fdm/README.md) | 直径 60 mm，为 0.4 mm 喷嘴简化细节 |
| 解压器 | [解压按键 · FDM](models/fidget-button-fdm/README.md) | 四件装配，可更换弹片 |
| 解压器 | [键盘解压按键器 · FDM](models/keyboard-fidget-fdm/README.md) | 四件装配，旋转底盖与装配动画 |
| 变形玩具 | [四叶伸缩星盘玩具 · FDM](models/retractable-shuriken-fdm/README.md) | 七件装配，四翼联动与装配动画 |
| 变形玩具 | [星链伸缩杖 · FDM](models/star-chain-fdm/README.md) | 11 件装配，五个伸缩关节 |
| 车模 | [Volvo XC60 2022 智远豪华版 · FDM](models/volvo-xc60-2022/README.md) | 1:24，52 个打印零件，需另备五金 |

模型说明中的下载链接相对生成目录，构建后在网页中使用。各模型已有的几何与切片检查结果见说明末尾。

## 开始使用

需要 Node.js 22.12+、Python 3.12 和 Git。

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
npm ci
npm run dev
```

开发命令会先增量构建模型，再启动服务；打开终端显示的地址。Windows 安装依赖使用 `.venv\Scripts\python -m pip install -r requirements.txt`。

## 常用命令

| 命令 | 用途 |
| --- | --- |
| `npm run build` | 按依赖顺序增量构建模型并发布站点；`-- --force` 强制重建全部模型 |
| `npm run dev` | 增量构建模型后启动开发服务，可透传 Vite 参数 |
| `npm run preview` | 预览已经构建的站点 |
| `npm test` | 运行流程与独立算法测试 |
| `npm run test:e2e` | 构建站点并运行浏览器测试；首次先执行 `npx playwright install chromium` |

模型文件只提交源码及导入源模型；生成模型、预览和校验报告位于 `build/models/`，不提交。修改模型后运行 `npm run build`。

模型接入、目录约定、增量构建、部署和测试见 [开发指南](docs/development.md)，装配动画数据约定见 [装配动画参考](docs/assembly.md)。

## 协作规范

- 工艺版本命名为“模型名 · 工艺”，尺寸写入参数和说明。
- 修改生成源码后重建，同步受影响的变体、预览、报告、说明和测试。
- 文档只写事实、参数、操作步骤、检查结果和具体问题。保留影响选件、打印、装配和安全使用的提醒，省去免责套话和重复说明。实物效果只记录用户反馈，内部工具诊断留在报告中。

## FDM 设计与验证

- **尺寸与细节**：按打印方向、层高和实际线宽设计，关键轮廓留足打印余量。区分实体厚度、配合间隙和建模辅助量，不能仅凭尺寸小于喷嘴直径判断可打印性；例如，0.20 mm 间隙与同厚度承力薄壁的要求不同。
- **定位与承力**：优先采用粗壮、简洁的承靠和连接，避免依赖细小卡齿、极小间隙或微量过盈。分别明确定位、临时保持和最终固定方式。
- **可拆卸连接**：需防脱时采用弹性预紧、机械锁止、磁吸或螺纹等结构，不能只靠尺寸吻合或自重。考虑打印误差、材料蠕变和反复拆装对保持力的影响。
- **永久连接**：采用胶粘固定时，预留足够的粘接面和操作空间，在装配说明中明确用胶位置。

## FDM 浮雕设计

- 造型浮雕按物体体积塑形，避免把照片阴影刻成凹槽。耗材叠层画按灰度映射覆盖料层数。
- 按成品尺寸简化轮廓和碎纹，优先保留主体辨识特征。人物和雕塑以参考图确定姿态与比例。
- 文字先留足笔画宽度、字孔、字距和图文间隔，再安排周围图案。
- 合并高度场时，按体块关系取较大值或平滑混合，避免交叠处出现异常高点。
- 局部修改只调整目标区域的高度和过渡，清除旧轮廓残留，避免接缝鼓包或全局归一化改变其他区域。

## 模型制作检查范围

1. **基础几何**：核对实际尺寸。打印网格检查封闭性、绕序、退化面和各实体正体积。
2. **静态装配**：核对零件装配位置和静态干涉，区分设计接触与意外重叠。
3. **关键间隙**：核对主要配合处的名义间隙，弹性配合另核对设计预压量与变形空间。
4. **基础切片**：核对输入模型、机型、喷嘴、材料、层高和切片结果，查看警告、预计时间及耗材。核对支撑开关、类型和各盘是否生成支撑，结合预览查看明显悬垂和支撑拆除空间。

未经用户明确要求，不得增加更多检查项目、脚本、测试或报告要求。

## 切片工具与执行要求

- **BambuStudio 从首次运行起必须在沙盒外执行，并遵循环境审批规则**，包括 GUI、CLI 和脚本间接调用；仅读取安装目录中的配置文件除外。
- 模型切片统一使用以下入口，仅支持已登记模型；用 `tools/slice-model.sh --list` 查看列表。审批前缀可用 `["tools/slice-model.sh"]`。

```sh
tools/slice-model.sh <模型 ID> [--log-file <路径>] [参数...]
```

保存日志示例（同样须在沙盒外执行）：

```sh
tools/slice-model.sh keyboard-fidget-fdm --log-file "tmp/slicing logs/keyboard.log"
```

`--log-file` 自动合并标准输出与错误输出、创建父目录并覆盖旧日志，无需外层重定向；相对路径以仓库根目录为基准。
