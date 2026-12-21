import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import prepare


class CollectionCandidate(unittest.TestCase):
    def test_purpose(self):
        template = (prepare.ROOT / 'README.package.md').read_text()
        version = '11.0.2-preview.local.20261221.1'
        preview = prepare.candidate_readme(template, version, None)
        self.assertIn('仅供隔离验证', preview)
        self.assertNotIn('内部生产候选', preview)
        internal = prepare.candidate_readme(template, version, prepare.INTERNAL)
        for value in (version, '同一主体自有系统', '内部构建、部署、备份与恢复', '未授权外发或跨主体交付',
                      '不改变 MIT 许可授予的权利', 'Tyler Carlson', 'LICENSE', '[14.0.2]'):
            self.assertIn(value, internal)
        self.assertNotIn('仅供隔离验证', internal)
        self.assertNotIn('nuget.org', internal)
        with self.assertRaisesRegex(ValueError, '未知候选用途'):
            prepare.candidate_readme(template, version, 'public')

    def test_version(self):
        prepare.validate_version('11.0.2-preview.local.20261221.1')
        for value in ('11.0.1', '11.0.2', '11.0.2-preview.local.20261221.0',
                      '11.0.2-preview.local.20260229.1', '13.0.0-unified.20261221.1'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                prepare.validate_version(value)

    def test_wrong_source(self):
        with patch.object(prepare, 'git', side_effect=[b'maintenance/v11', b'https://example.invalid']):
            with self.assertRaisesRegex(ValueError, '来源不符'):
                prepare.inputs()

    def test_missing_or_changed_input(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / 'input'
            target = Path(directory) / 'target'
            with self.assertRaises(FileNotFoundError):
                prepare.copy_checked(source, target, prepare.SYMBOL)
            source.write_bytes(b'changed')
            for digest in (prepare.ARCHIVES[prepare.ENGINE_FILE.lower()], prepare.SYMBOL):
                with self.assertRaisesRegex(ValueError, '摘要不符'):
                    prepare.copy_checked(source, target, digest)
            self.assertFalse(target.exists())

    def test_old_engine(self):
        with patch.object(prepare, 'inputs', return_value={}):
            with self.assertRaisesRegex(ValueError, '版本不符'):
                prepare.prepare(Path('.'), '11.0.2-preview.local.20261221.1',
                                Path('Du.AutoMapper.14.0.1.nupkg'), Path('Du.AutoMapper.14.0.2.snupkg'))


if __name__ == '__main__':
    unittest.main()
