"""
基础测试套件
"""

import pytest
from pathlib import Path
import tempfile

from whu_thesis.format_rules import FormatRuleEngine
from whu_thesis.health import HealthChecker
from whu_thesis.converter import ThesisConverter


class TestFormatRuleEngine:
    """测试格式规则引擎"""

    def test_load_builtin_template(self):
        engine = FormatRuleEngine()
        engine._load_builtin('whu_phd')
        assert engine.get('meta.school') == '武汉大学'
        assert engine.get('meta.degree') == '博士'

    def test_validate_builtin(self):
        engine = FormatRuleEngine()
        engine._load_builtin('whu_phd')
        result = engine.validate()
        assert result['valid'] is True
        assert len(result['errors']) == 0

    def test_get_nested_value(self):
        engine = FormatRuleEngine()
        engine._load_builtin('whu_phd')
        assert engine.get('page.margin.left') == '30mm'
        assert engine.get('nonexistent.key', 'default') == 'default'


class TestHealthChecker:
    """测试健康度检查器"""

    def test_check_minimal_document(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False, encoding='utf-8') as f:
            f.write("""---
title: Test
---

# 绪论

一些内容。

# 结论

结论内容。

# 参考文献

[1] 作者. 测试[J]. 期刊, 2024, 1(1): 1-10.
""")
            path = f.name

        try:
            checker = HealthChecker()
            result = checker.check(path)
            assert 'overall_score' in result
            assert 'checks' in result
            assert len(result['checks']) > 0
        finally:
            Path(path).unlink()

    def test_empty_document(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False, encoding='utf-8') as f:
            f.write("# 标题\n\n内容。")
            path = f.name

        try:
            checker = HealthChecker()
            result = checker.check(path)
            assert result['overall_score'] < 100
            assert result['overall_status'] in ['warning', 'critical']
        finally:
            Path(path).unlink()


class TestConverter:
    """测试转换器（需要 Pandoc 环境）"""

    @pytest.mark.skipif(
        not pytest.importorskip('subprocess').run(['pandoc', '--version'], capture_output=True).returncode == 0,
        reason="Pandoc not installed"
    )
    def test_pandoc_conversion(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False, encoding='utf-8') as f:
            f.write("# 测试论文\n\n这是正文。\n")
            md_path = f.name

        output_path = md_path.replace('.md', '.docx')

        try:
            converter = ThesisConverter()
            result = converter.convert(md_path, output_path)
            assert Path(result).exists()
            assert Path(result).stat().st_size > 0
        finally:
            Path(md_path).unlink(missing_ok=True)
            Path(output_path).unlink(missing_ok=True)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
