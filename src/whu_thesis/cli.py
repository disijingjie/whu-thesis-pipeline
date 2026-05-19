"""
命令行接口
"""

import os
import sys
import json
from pathlib import Path

import click

from .converter import ThesisConverter, convert_thesis
from .health import HealthChecker
from .format_rules import FormatRuleEngine


@click.group()
@click.version_option(version="0.1.0")
def main():
    """WHU Thesis Pipeline - Markdown 论文排版工具"""
    pass


@main.command()
@click.argument('project_name')
@click.option('--template', '-t', default='whu_phd', help='模板名称')
def init(project_name: str, template: str):
    """初始化论文项目"""
    project_path = Path(project_name)
    if project_path.exists():
        click.echo(f"错误：目录 {project_name} 已存在", err=True)
        sys.exit(1)

    # 创建目录结构
    dirs = ['chapters', 'figures', 'references', 'templates']
    for d in dirs:
        (project_path / d).mkdir(parents=True)

    # 复制配置文件
    try:
        engine = FormatRuleEngine()
        engine._load_builtin(template)
        engine.export_template(project_path / 'config' / f'{template}.yaml')
    except ValueError as e:
        click.echo(f"警告：{e}，使用默认配置", err=True)
        (project_path / 'config').mkdir(exist_ok=True)

    # 创建示例章节
    sample_chapter = project_path / 'chapters' / '01-introduction.md'
    sample_chapter.write_text("""# 绪论

## 研究背景

在这里开始你的论文...

## 研究意义

...""", encoding='utf-8')

    # 创建主文件
    main_file = project_path / 'thesis.md'
    main_file.write_text(f"""---
title: 论文标题
author: 你的名字
supervisor: 导师姓名
school: 武汉大学
degree: 博士
---

# 摘要

在这里写中文摘要...

**关键词：** 关键词1；关键词2；关键词3

---

# Abstract

Write your English abstract here...

**Keywords:** keyword1, keyword2, keyword3

---

{{{{include chapters/01-introduction.md}}}}

---

# 参考文献

[1] 作者. 题名[J]. 刊名, 年, 卷(期): 页码.
""", encoding='utf-8')

    click.echo(f"项目已创建：{project_name}/")
    click.echo("目录结构：")
    for d in dirs + ['config']:
        click.echo(f"  {d}/")
    click.echo("\n开始写作：")
    click.echo(f"  cd {project_name}")
    click.echo("  编辑 chapters/*.md 文件")


@main.command()
@click.argument('md_file', type=click.Path(exists=True))
@click.option('--output', '-o', default='thesis.docx', help='输出文件名')
@click.option('--config', '-c', help='配置文件路径')
@click.option('--template-docx', help='Word 参考模板')
def build(md_file: str, output: str, config: str, template_docx: str):
    """构建 DOCX"""
    click.echo(f"正在转换：{md_file} → {output}")

    try:
        result = convert_thesis(md_file, output, config)
        click.echo(f"生成成功：{result}")
    except Exception as e:
        click.echo(f"转换失败：{e}", err=True)
        sys.exit(1)


@main.command()
@click.argument('md_file', type=click.Path(exists=True))
@click.option('--config', '-c', help='配置文件路径')
@click.option('--json-output', is_flag=True, help='输出 JSON 格式')
def health(md_file: str, config: str, json_output: bool):
    """检查论文健康度"""
    checker = HealthChecker(config)
    result = checker.check(md_file)

    if json_output:
        click.echo(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        click.echo("=" * 50)
        click.echo(f"论文健康度检查报告")
        click.echo("=" * 50)
        click.echo(f"综合评分：{result['overall_score']} / 100")
        click.echo(f"整体状态：{result['overall_status']}")
        click.echo()

        for check in result['checks']:
            status = "通过" if check['passed'] else "未通过"
            emoji = "✓" if check['passed'] else "✗"
            click.echo(f"{emoji} {check['name']} ({check['score']}分) - {status}")
            if check['details']:
                for detail in check['details']:
                    click.echo(f"    • {detail}")
            click.echo()


@main.command()
def list_templates():
    """列出可用模板"""
    templates = FormatRuleEngine.list_builtin_templates()
    click.echo("内置模板：")
    for name, desc in templates.items():
        click.echo(f"  {name:15s} - {desc}")


@main.command()
@click.argument('template_name')
def validate_template(template_name: str):
    """验证模板配置"""
    try:
        engine = FormatRuleEngine()
        engine._load_builtin(template_name)
        result = engine.validate()

        if result['valid']:
            click.echo(f"模板 '{template_name}' 配置有效")
        else:
            click.echo(f"模板 '{template_name}' 配置有误：")
            for error in result['errors']:
                click.echo(f"  [错误] {error}")

        for warning in result['warnings']:
            click.echo(f"  [警告] {warning}")

    except ValueError as e:
        click.echo(f"模板不存在：{e}", err=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
