# xlsx 投递跟踪表重建 Schema

当 `机器人公司简历投递表.xlsx` 文件不存在时（环境迁移、WSL 删除等），按此 schema 用 openpyxl 重建。

## 文件路径

```
<vault>/03-职业规划/机器人公司简历投递表.xlsx
```

## Sheet 1: 投递记录

### 表头（第 1 行，冻结 + 加粗 + 蓝色背景 #4472C4 + 白色字体）

```
A: 序号 | B: 公司 | C: 岗位 | D: 城市 | E: 投递日期 | F: 投递渠道 | G: 状态 | H: 面试轮次 | I: 面试日期 | J: 薪资范围 | K: 融资阶段 | L: 备注/面试总结
```

### 列宽

```
A:6 | B:12 | C:20 | D:8 | E:12 | F:10 | G:14 | H:8 | I:12 | J:14 | K:12 | L:40
```

### 状态颜色规则（G 列）

| 状态 | 填充色 |
|------|--------|
| 待投递 | 无 |
| 已投递 | `FFC000`（橙色） |
| 已面试-待定 | `5B9BD5`（蓝色） |
| 已面试-通过 | `92D050`（绿色） |
| 已面试-淘汰 | `FF6B6B`（红色） |
| 已拒 offer | `D9D9D9`（灰色） |
| 已接受 offer | `00B050`（深绿） |

### 示例数据行（已有面试记录）

```
1 | 巢匠 | ROS软件开发工程师 | 深圳 | 2026.6.10 | Boss直聘 | 已面试-淘汰 | 2 | 2026.6.18 | 15-20K | A轮 | ~40min; CTO面; CS基础+架构均为短板
2 | 田螺布 | 机器人软件开发工程师 | 上海 | 2026.6.12 | 猎头 | 已面试-淘汰 | 2 | 2026.6.20 | 18-25K | 天使轮 | ~40min; 基础全崩+AI依赖严重
```

## Sheet 2: 面试题库

### 表头

```
A: 分类 | B: 问题 | C: 出现次数 | D: 掌握程度 | E: 备注
```

### 分类

C++ / ROS / SLAM / 视觉 / 项目 / 系统 / 行为 / 反问

### 掌握程度颜色

| 程度 | 填充色 |
|------|--------|
| ✅ 熟练 | `92D050` |
| ⚠️ 需加强 | `FFC000` |
| 🔴 薄弱 | `FF6B6B` |

## Sheet 3: 薪资对比

### 表头

```
A: 公司 | B: 城市 | C: 月薪范围(K) | D: 年薪(万) | E: 公积金% | F: 房租/月 | G: 生活成本/月 | H: 月可存 | I: 年可存(万) | J: 融资阶段 | K: 规模 | L: 备注
```

### 公式

- D 列: `=C*12/10000` （注意 C 为 K 单位时）
- H 列: 月薪中位数 - 房租 - 生活成本 - 税
- I 列: `=H*12/10000`

## 重建代码

```python
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

wb = Workbook()

# --- Sheet 1: 投递记录 ---
ws1 = wb.active
ws1.title = "投递记录"

headers1 = ["序号", "公司", "岗位", "城市", "投递日期", "投递渠道", "状态",
            "面试轮次", "面试日期", "薪资范围", "融资阶段", "备注/面试总结"]
widths1 = [6, 12, 20, 8, 12, 10, 14, 8, 12, 14, 12, 40]

header_font = Font(name="微软雅黑", bold=True, color="FFFFFF", size=11)
header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
header_align = Alignment(horizontal="center", vertical="center")
thin_border = Border(
    left=Side(style="thin"), right=Side(style="thin"),
    top=Side(style="thin"), bottom=Side(style="thin")
)

for col_idx, (header, width) in enumerate(zip(headers1, widths1), 1):
    cell = ws1.cell(row=1, column=col_idx, value=header)
    cell.font = header_font
    cell.fill = header_fill
    cell.alignment = header_align
    cell.border = thin_border
    ws1.column_dimensions[get_column_letter(col_idx)].width = width

# Freeze header
ws1.freeze_panes = "A2"

# ... (repeat for Sheet 2 & 3)

wb.save("机器人公司简历投递表.xlsx")
```

## 注意事项

- openpyxl 写入时不能有 Excel 进程打开同名文件（Windows 文件锁）
- 日期格式统一为 `YYYY.M.D`（点分隔，便于排序）
- 公司名使用中文简称，保持与 Obsidian 笔记一致
