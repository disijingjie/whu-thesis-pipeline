"""
双引擎转换器：Pandoc + python-docx
"""

import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from docx import Document
from docx.shared import Pt, Mm, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from .format_rules import FormatRuleEngine


class ThesisConverter:
    """Markdown → DOCX 双引擎转换器"""

    def __init__(self, config_path: Optional[str] = None):
        self.engine = FormatRuleEngine(config_path)
        self.rules = self.engine.rules

    def convert(self, md_path: str, output_path: str, template_docx: Optional[str] = None):
        """
        双阶段转换：
        1. Pandoc 生成基础 DOCX
        2. python-docx 精细调整格式
        """
        md_path = Path(md_path)
        output_path = Path(output_path)

        if not md_path.exists():
            raise FileNotFoundError(f"Markdown file not found: {md_path}")

        # 阶段 1：Pandoc 转换
        stage1_path = output_path.with_suffix('.stage1.docx')
        self._pandoc_convert(md_path, stage1_path, template_docx)

        # 阶段 2：python-docx 精修
        self._post_process(stage1_path, output_path)

        # 清理临时文件
        if stage1_path.exists():
            stage1_path.unlink()

        return output_path

    def _pandoc_convert(self, md_path: Path, output_path: Path, template_docx: Optional[str] = None):
        """使用 Pandoc 进行基础转换"""
        cmd = [
            'pandoc',
            str(md_path),
            '-o', str(output_path),
            '--from', 'markdown+yaml_metadata_block+footnotes+pipe_tables',
            '--to', 'docx',
            '--resource-path', str(md_path.parent),
            '--embed-resources',
        ]

        # 如果有 Lua filter
        lua_filter = Path(__file__).parent.parent / 'filters' / 'whu-thesis.lua'
        if lua_filter.exists():
            cmd.extend(['--lua-filter', str(lua_filter)])

        # 如果有参考模板
        if template_docx and Path(template_docx).exists():
            cmd.extend(['--reference-doc', template_docx])

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Pandoc conversion failed: {result.stderr}")

    def _post_process(self, input_path: Path, output_path: Path):
        """使用 python-docx 进行精细格式调整"""
        doc = Document(str(input_path))

        self._apply_page_setup(doc)
        self._apply_styles(doc)
        self._apply_header_footer(doc)
        self._fix_footnotes(doc)
        self._fix_figures_tables(doc)

        doc.save(str(output_path))

    def _apply_page_setup(self, doc: Document):
        """应用页面设置（页边距、纸张大小）"""
        page = self.rules.get('page', {})
        margin = page.get('margin', {})

        for section in doc.sections:
            section.page_width = Mm(page.get('width', 210))
            section.page_height = Mm(page.get('height', 297))
            section.top_margin = Mm(margin.get('top', 25))
            section.bottom_margin = Mm(margin.get('bottom', 25))
            section.left_margin = Mm(margin.get('left', 30))
            section.right_margin = Mm(margin.get('right', 25))

    def _apply_styles(self, doc: Document):
        """应用字体和段落样式"""
        typo = self.rules.get('typography', {})
        font_cfg = typo.get('font', {})
        size_cfg = typo.get('size', {})
        line_spacing = typo.get('line_spacing', 1.5)

        # 正文样式
        style = doc.styles['Normal']
        font = style.font
        font.name = font_cfg.get('main_en', 'Times New Roman')
        font.size = Pt(self._parse_font_size(size_cfg.get('body', '12pt')))
        font.element.rPr.rFonts.set(qn('w:eastAsia'), font_cfg.get('main', '宋体'))

        # 段落格式
        pf = style.paragraph_format
        pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
        pf.line_spacing = line_spacing
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)

        # 标题样式
        heading_fonts = {
            'Heading 1': (font_cfg.get('heading', '黑体'), size_cfg.get('heading1', '16pt')),
            'Heading 2': (font_cfg.get('heading2', '楷体'), size_cfg.get('heading2', '15pt')),
            'Heading 3': (font_cfg.get('heading', '黑体'), size_cfg.get('heading3', '14pt')),
        }

        for style_name, (font_name, size_str) in heading_fonts.items():
            if style_name in doc.styles:
                hs = doc.styles[style_name]
                hs.font.name = 'Times New Roman'
                hs.font.size = Pt(self._parse_font_size(size_str))
                hs.font.bold = True
                hs.font.element.rPr.rFonts.set(qn('w:eastAsia'), font_name)
                hs.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
                hs.paragraph_format.line_spacing = line_spacing

    def _apply_header_footer(self, doc: Document):
        """应用页眉页脚"""
        hf = self.rules.get('header_footer', {})
        header_cfg = hf.get('header', {})
        footer_cfg = hf.get('footer', {})

        for section in doc.sections:
            # 页眉
            if header_cfg.get('enabled'):
                header = section.header
                header.is_linked_to_previous = False
                if header.paragraphs:
                    p = header.paragraphs[0]
                    p.text = header_cfg.get('content', '')
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    p.runs[0].font.size = Pt(header_cfg.get('font_size', 10.5))

            # 页脚（页码）
            if footer_cfg.get('page_number'):
                footer = section.footer
                footer.is_linked_to_previous = False
                self._add_page_number(footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph())

    def _add_page_number(self, paragraph):
        """添加页码域"""
        run = paragraph.add_run()
        fldChar1 = OxmlElement('w:fldChar')
        fldChar1.set(qn('w:fldCharType'), 'begin')

        instrText = OxmlElement('w:instrText')
        instrText.set(qn('xml:space'), 'preserve')
        instrText.text = "PAGE"

        fldChar2 = OxmlElement('w:fldChar')
        fldChar2.set(qn('w:fldCharType'), 'end')

        run._r.append(fldChar1)
        run._r.append(instrText)
        run._r.append(fldChar2)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def _fix_footnotes(self, doc: Document):
        """修复脚注格式"""
        # python-docx 对脚注支持有限，这里做基础样式调整
        pass

    def _fix_figures_tables(self, doc: Document):
        """修复图表标题格式"""
        ft = self.rules.get('figures_tables', {})
        fig_cfg = ft.get('figure', {})
        tbl_cfg = ft.get('table', {})

        # 居中对齐所有图片和表格
        for para in doc.paragraphs:
            text = para.text.strip()
            if text.startswith('图') or text.startswith('表'):
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in para.runs:
                    run.font.size = Pt(fig_cfg.get('font_size', 10.5))

    def _parse_font_size(self, size_str: str) -> float:
        """解析字号字符串为磅值"""
        size_map = {
            '初号': 42, '小初': 36, '一号': 26, '小一': 24,
            '二号': 22, '小二': 18, '三号': 16, '小三': 15,
            '四号': 14, '小四': 12, '五号': 10.5, '小五': 9,
            '六号': 7.5, '小六': 6.5, '七号': 5.5, '八号': 5,
        }
        if size_str in size_map:
            return size_map[size_str]
        # 解析 "12pt" 格式
        match = re.match(r'(\d+(?:\.\d+)?)\s*pt', size_str, re.I)
        if match:
            return float(match.group(1))
        return 12.0


def convert_thesis(md_path: str, output_path: str, config_path: Optional[str] = None):
    """便捷函数：直接转换论文"""
    converter = ThesisConverter(config_path)
    return converter.convert(md_path, output_path)
