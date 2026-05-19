# WHU Thesis Pipeline

> Markdown → DOCX 论文排版流水线 | 武汉大学博士/硕士论文专用

受 [nju-thesis-markdown](https://github.com/centixkadon/nju-thesis-markdown) 启发，为武汉大学研究生打造的 Markdown 论文写作与排版工具。

---

## 核心特性

| 特性 | 说明 |
|:---|:---|
| **双引擎转换** | Pandoc 通用转换 + python-docx 精细控制，兼顾效率与精度 |
| **8维度健康度检查** | 章节结构、参考文献、图片、表格、摘要、中英文比例、引用完整性、格式规范 |
| **YAML 规则引擎** | 格式规则可配置，支持多学校模板扩展 |
| **Pandoc Lua Filter** | 自定义 Markdown 解析，支持脚注、图表交叉引用 |
| **一键 DOCX 导出** | 生成符合武大研究生院格式的 Word 文档 |

---

## 快速开始

```bash
# 安装
pip install -e .

# 初始化论文项目
whu-thesis init my-thesis

# 写作（使用 Markdown）
cd my-thesis
# 编辑 chapters/*.md

# 检查健康度
whu-thesis health

# 生成 DOCX
whu-thesis build --output thesis.docx
```

---

## 项目结构

```
my-thesis/
├── config/
│   └── whu_phd.yaml          # 格式规则配置
├── chapters/
│   ├── 01-introduction.md
│   ├── 02-literature.md
│   └── ...
├── figures/
│   └── fig-1.png
├── references/
│   └── refs.bib
├── templates/
│   └── whu-reference.docx    # Word 样式模板
└── thesis.md                 # 主文件（合并入口）
```

---

## 格式规则（config/whu_phd.yaml）

```yaml
school: 武汉大学
 degree: 博士
title: 论文标题
author: 姓名
supervisor: 导师姓名
major: 专业名称

typography:
  font:
    main: 宋体
    sans: 黑体
    mono: Courier New
    size: 小四（12pt）
  line_spacing: 1.5
  page:
    width: 210mm
    height: 297mm
    margin:
      top: 25mm
      bottom: 25mm
      left: 30mm
      right: 25mm

structure:
  chapters:
    - 绪论
    - 文献综述
    - 理论基础
    - 研究设计
    - 实证分析
    - 结论与展望
  required_elements:
    - 摘要（中英文）
    - 目录
    - 参考文献
    - 致谢
    - 攻读学位期间科研成果
```

---

## 技术架构

```
Markdown 源文件
      │
      ▼
┌─────────────┐
│ Pandoc 引擎 │  ──→ 通用结构转换
└──────┬──────┘
       │
       ▼
┌──────────────┐
│ python-docx  │  ──→ 精细格式控制（页眉/页脚/样式）
│ 后处理引擎    │
└──────┬───────┘
       │
       ▼
   DOCX 输出
```

---

## 与 OGD-Collector Pro 的关系

本项目是独立开源工具，同时作为 [OGD-Collector Pro](https://github.com/disijingjie/ogd-collector-pro) 论文工坊的子模块集成，提供在线 Markdown 编辑与导出能力。

---

## 许可证

MIT License © 2026 文明
