"""
YAML 格式规则引擎
支持多学校模板扩展
"""

import yaml
from pathlib import Path
from typing import Dict, Any, Optional


class FormatRuleEngine:
    """格式规则引擎"""

    # 内置模板
    BUILTIN_TEMPLATES = {
        'whu_phd': '武汉大学博士学位论文',
        'whu_master': '武汉大学硕士学位论文',
    }

    def __init__(self, config_path: Optional[str] = None):
        self.rules: Dict[str, Any] = {}
        self.template_name = 'custom'

        if config_path:
            self.load_config(config_path)
        else:
            self._load_builtin('whu_phd')

    def load_config(self, path: str):
        """加载自定义配置"""
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {path}")

        with open(path, 'r', encoding='utf-8') as f:
            self.rules = yaml.safe_load(f)

        self.template_name = self.rules.get('meta', {}).get('school', 'custom')

    def _load_builtin(self, name: str):
        """加载内置模板"""
        builtin_path = Path(__file__).parent.parent / 'config' / f'{name}.yaml'
        if builtin_path.exists():
            self.load_config(str(builtin_path))
            self.template_name = name
        else:
            raise ValueError(f"Builtin template not found: {name}")

    def get(self, key: str, default: Any = None) -> Any:
        """获取规则值"""
        keys = key.split('.')
        value = self.rules
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default
        return value

    def validate(self) -> Dict[str, Any]:
        """验证配置完整性"""
        errors = []
        warnings = []

        # 必需字段
        required_fields = [
            'meta.school',
            'meta.degree',
            'typography.font.main',
            'typography.font.main_en',
            'page.margin.top',
            'page.margin.bottom',
            'page.margin.left',
            'page.margin.right',
        ]

        for field in required_fields:
            if self.get(field) is None:
                errors.append(f"缺少必需字段: {field}")

        # 警告
        if not self.get('structure.body_chapters.min_count'):
            warnings.append("未设置最少章节数")

        if not self.get('health_check'):
            warnings.append("未配置健康度检查规则")

        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings,
        }

    def export_template(self, output_path: str, template_name: Optional[str] = None):
        """导出模板文件供其他项目使用"""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            yaml.dump(self.rules, f, allow_unicode=True, sort_keys=False)

    @classmethod
    def list_builtin_templates(cls) -> Dict[str, str]:
        """列出所有内置模板"""
        return cls.BUILTIN_TEMPLATES.copy()
