"""
8维度论文健康度检查器
"""

import re
import os
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field


@dataclass
class CheckResult:
    name: str
    passed: bool
    score: float  # 0-100
    message: str
    details: List[str] = field(default_factory=list)


class HealthChecker:
    """论文健康度检查器"""

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path
        self.rules = self._load_rules()

    def _load_rules(self) -> Dict:
        """加载检查规则"""
        if self.config_path and Path(self.config_path).exists():
            import yaml
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            return config.get('health_check', {})
        return {}

    def check(self, md_path: str) -> Dict[str, Any]:
        """执行全维度检查"""
        md_path = Path(md_path)
        if not md_path.exists():
            raise FileNotFoundError(f"File not found: {md_path}")

        text = md_path.read_text(encoding='utf-8')

        results = []
        results.append(self._check_chapter_structure(text))
        results.append(self._check_references(text))
        results.append(self._check_figures(text, md_path.parent))
        results.append(self._check_tables(text))
        results.append(self._check_abstract(text))
        results.append(self._check_citation_integrity(text))
        results.append(self._check_format_compliance(text))

        total_score = sum(r.score for r in results) / len(results)

        return {
            'overall_score': round(total_score, 1),
            'overall_status': 'healthy' if total_score >= 80 else 'warning' if total_score >= 60 else 'critical',
            'checks': [
                {
                    'name': r.name,
                    'passed': r.passed,
                    'score': r.score,
                    'message': r.message,
                    'details': r.details
                }
                for r in results
            ]
        }

    def _check_chapter_structure(self, text: str) -> CheckResult:
        """检查章节结构"""
        rules = self.rules.get('chapter_structure', {})
        if not rules.get('enabled', True):
            return CheckResult('章节结构', True, 100, '检查已跳过')

        # 提取章节标题
        chapters = re.findall(r'^#{1,2}\s+(.+)$', text, re.MULTILINE)
        chapter_count = len(chapters)

        min_c = rules.get('min_chapters', 5)
        max_c = rules.get('max_chapters', 8)
        required = rules.get('required_chapters', [])

        details = [f"检测到 {chapter_count} 个章节"]
        score = 100

        if chapter_count < min_c:
            score -= 20
            details.append(f"章节数不足（要求至少 {min_c} 章）")
        if chapter_count > max_c:
            score -= 10
            details.append(f"章节数过多（建议不超过 {max_c} 章）")

        for req in required:
            found = any(req in ch for ch in chapters)
            if not found:
                score -= 15
                details.append(f"缺少必需章节：{req}")

        passed = score >= 80
        return CheckResult('章节结构', passed, max(0, score),
                          '结构完整' if passed else '结构存在问题', details)

    def _check_references(self, text: str) -> CheckResult:
        """检查参考文献"""
        rules = self.rules.get('references', {})
        if not rules.get('enabled', True):
            return CheckResult('参考文献', True, 100, '检查已跳过')

        # 提取参考文献列表
        refs = re.findall(r'^\[\d+\]\s+.+$', text, re.MULTILINE)
        ref_count = len(refs)

        min_count = rules.get('min_count', 80)
        cn_en_ratio = rules.get('cn_en_ratio', [0.6, 0.9])

        details = [f"参考文献总数：{ref_count}"]
        score = 100

        if ref_count < min_count:
            score -= max(0, (min_count - ref_count) * 0.5)
            details.append(f"参考文献数量不足（要求至少 {min_count} 篇）")

        # 中英文比例
        cn_count = sum(1 for r in refs if re.search(r'[\u4e00-\u9fff]', r))
        if ref_count > 0:
            cn_ratio = cn_count / ref_count
            details.append(f"中文文献占比：{cn_ratio:.1%}")
            if not (cn_en_ratio[0] <= cn_ratio <= cn_en_ratio[1]):
                score -= 10
                details.append(f"中英文比例异常（建议 {cn_en_ratio[0]:.0%}-{cn_en_ratio[1]:.0%}）")

        passed = score >= 80
        return CheckResult('参考文献', passed, max(0, score),
                          '参考文献规范' if passed else '参考文献需完善', details)

    def _check_figures(self, text: str, base_path: Path) -> CheckResult:
        """检查图片"""
        rules = self.rules.get('figures', {})
        if not rules.get('enabled', True):
            return CheckResult('图片图表', True, 100, '检查已跳过')

        # Markdown 图片语法
        md_images = re.findall(r'!\[([^\]]*)\]\(([^)]+)\)', text)
        # HTML img 标签
        html_images = re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', text)

        all_images = md_images + [(None, src) for src in html_images]
        img_count = len(all_images)

        min_count = rules.get('min_count', 10)
        details = [f"图片总数：{img_count}"]
        score = 100

        if img_count < min_count:
            score -= max(0, (min_count - img_count) * 2)
            details.append(f"图片数量不足（建议至少 {min_count} 张）")

        # 检查图片文件是否存在
        missing = []
        for _, src in all_images:
            img_path = base_path / src
            if not img_path.exists():
                missing.append(src)

        if missing:
            score -= min(30, len(missing) * 5)
            details.append(f"缺失图片：{len(missing)} 张")

        passed = score >= 80
        return CheckResult('图片图表', passed, max(0, score),
                          '图片完整' if passed else '图片需补充', details)

    def _check_tables(self, text: str) -> CheckResult:
        """检查表格"""
        rules = self.rules.get('tables', {})
        if not rules.get('enabled', True):
            return CheckResult('表格数据', True, 100, '检查已跳过')

        # Markdown 表格
        tables = re.findall(r'\|.+\|.+\|', text)
        # 去重（表头行）
        table_headers = [t for t in tables if '---' in t or '===' in t]
        table_count = len(table_headers)

        min_count = rules.get('min_count', 5)
        details = [f"表格总数：{table_count}"]
        score = 100

        if table_count < min_count:
            score -= max(0, (min_count - table_count) * 3)
            details.append(f"表格数量不足（建议至少 {min_count} 个）")

        passed = score >= 80
        return CheckResult('表格数据', passed, max(0, score),
                          '表格规范' if passed else '表格需补充', details)

    def _check_abstract(self, text: str) -> CheckResult:
        """检查摘要"""
        rules = self.rules.get('abstract', {})
        if not rules.get('enabled', True):
            return CheckResult('摘要关键词', True, 100, '检查已跳过')

        details = []
        score = 100

        # 中文摘要
        cn_abstract_match = re.search(r'##?\s*摘要\s*\n+([\s\S]+?)(?=##?\s*(?:Abstract|关键词|引言|绪论))', text, re.I)
        if cn_abstract_match:
            cn_text = cn_abstract_match.group(1).strip()
            cn_chars = len(re.findall(r'[\u4e00-\u9fff]', cn_text))
            details.append(f"中文字数：{cn_chars}")

            cn_min = rules.get('cn_min_chars', 800)
            cn_max = rules.get('cn_max_chars', 1200)
            if cn_chars < cn_min:
                score -= 15
                details.append(f"中文摘要偏短（建议 {cn_min}-{cn_max} 字）")
            elif cn_chars > cn_max:
                score -= 5
                details.append(f"中文摘要偏长（建议 {cn_max} 字以内）")
        else:
            score -= 20
            details.append("未检测到中文摘要")

        # 英文摘要
        en_abstract_match = re.search(r'##?\s*Abstract\s*\n+([\s\S]+?)(?=##?\s*(?:Keywords|关键词|引言|绪论))', text, re.I)
        if en_abstract_match:
            en_text = en_abstract_match.group(1).strip()
            en_words = len(en_text.split())
            details.append(f"英文词数：{en_words}")

            en_min = rules.get('en_min_words', 500)
            en_max = rules.get('en_max_words', 800)
            if en_words < en_min:
                score -= 10
                details.append(f"英文摘要偏短（建议 {en_min}-{en_max} words）")
        else:
            score -= 15
            details.append("未检测到英文摘要")

        passed = score >= 80
        return CheckResult('摘要关键词', passed, max(0, score),
                          '摘要完整' if passed else '摘要需完善', details)

    def _check_citation_integrity(self, text: str) -> CheckResult:
        """检查引用完整性"""
        rules = self.rules.get('citation_integrity', {})
        if not rules.get('enabled', True):
            return CheckResult('引用完整性', True, 100, '检查已跳过')

        details = []
        score = 100

        # 提取正文引用 [^N] 或 [N]
        in_text_citations = set(re.findall(r'\[\^(\d+)\]', text))
        in_text_citations2 = set(re.findall(r'[^\[]\[(\d+)\][^\]]', text))
        all_cited = in_text_citations | in_text_citations2

        # 提取参考文献列表中的编号
        ref_numbers = set(re.findall(r'^\[(\d+)\]\s+', text, re.MULTILINE))

        if rules.get('check_orphan_refs'):
            orphan = ref_numbers - all_cited
            if orphan:
                score -= min(20, len(orphan) * 2)
                details.append(f"未引用文献：{len(orphan)} 篇")

        if rules.get('check_missing_refs'):
            missing = all_cited - ref_numbers
            if missing:
                score -= min(30, len(missing) * 3)
                details.append(f"引用但未列出：{len(missing)} 篇")

        details.append(f"正文引用：{len(all_cited)} 篇，参考文献列表：{len(ref_numbers)} 篇")

        passed = score >= 80
        return CheckResult('引用完整性', passed, max(0, score),
                          '引用完整' if passed else '引用存在问题', details)

    def _check_format_compliance(self, text: str) -> CheckResult:
        """检查格式合规性"""
        rules = self.rules.get('format_compliance', {})
        if not rules.get('enabled', True):
            return CheckResult('格式规范', True, 100, '检查已跳过')

        details = []
        score = 100

        # 检查是否有 YAML front matter
        if not text.strip().startswith('---'):
            score -= 10
            details.append("缺少 YAML front matter（元数据）")

        # 检查标题层级是否连续
        headings = re.findall(r'^(#{1,6})\s', text, re.MULTILINE)
        levels = [len(h) for h in headings]
        if levels:
            for i in range(1, len(levels)):
                if levels[i] > levels[i-1] + 1:
                    score -= 5
                    details.append("标题层级跳跃（如 # 直接到 ###）")
                    break

        passed = score >= 80
        return CheckResult('格式规范', passed, max(0, score),
                          '格式规范' if passed else '格式需调整', details)
