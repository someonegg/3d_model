# 四叶伸缩星盘玩具 · FDM：设计

本文件供源码维护使用，记录模型参数与设计约束；打印及装配步骤见同目录的 README.md。

## 核心参数

参数来源：`parameters.json`。

| 参数 | 数值 | 作用 |
| --- | --- | --- |
| `travel` / `rotation_degrees` | 15 mm / 60° | 每翼行程及对应转盘转角，决定伸缩幅度。 |
| `guide_clearance` | 0.25 mm / 侧 | 导向滑动间隙；增大更易滑动，也会增加晃动。 |
| `axial_clearance` | 总计 0.30 mm | 活动件上下方向的余量，避免被盖板夹紧。 |
| `clip_length` | 14 mm | 卡扣弹舌切缝长度，影响柔顺度与装拆配合。 |
| `hook_width` | 4.0 mm | 钩头与钩柱的切向宽度，底座侧窗每侧留 0.3 mm。 |
| `clip_width` | 2.0 mm | 弹舌宽度，影响卡扣强度与柔顺度。 |
| `clip_deflection` | 0.55 mm | 钩头径向扣入量，影响保持力与拆卸力度。 |
