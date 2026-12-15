import hashlib
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile


class CollectionPreparation(unittest.TestCase):
    def test_versions_before_export(self):
        with TemporaryDirectory() as directory:
            out = Path(directory) / 'source'
            archive = Path(directory) / 'metadata.zip'
            collection = '13.0.0-unified.20261215.1'
            engine = '16.2.0-unified.20261215.2'

            def prepare(version, dependency, expected=None):
                # 仅构造元数据测试输入，不参与实包消费。
                with ZipFile(archive, 'w') as package:
                    package.writestr('Du.AutoMapper.nuspec', '<package><metadata><id>Du.AutoMapper</id>'
                                     f'<version>{dependency}</version></metadata></package>')
                digest = expected or hashlib.sha256(archive.read_bytes()).hexdigest()
                return subprocess.run([sys.executable, '-B', Path(__file__).with_name('prepare.py'),
                                       out, version, archive, digest], capture_output=True, text=True)

            for version in ('11.0.1', '13.0.0', '13.0.0-unified.20260229.1', '13.0.0-unified.20261215.0'):
                with self.subTest(version=version):
                    result = prepare(version, engine)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertFalse(out.exists())
            for dependency in ('16.2.0-unified.bad', '16.2.0-unified.20261216.2', engine + '.3'):
                with self.subTest(dependency=dependency):
                    result = prepare(collection, dependency)
                    self.assertIn('需要同批', result.stderr)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(out.exists())
            self.assertIn('摘要不符', prepare(collection, engine, '0' * 64).stderr)
            self.assertFalse(out.exists())
            result = prepare(collection, engine)
            self.assertEqual(result.returncode, 0, result.stderr)
            project = ET.parse(out / 'src/AutoMapper.Collection/AutoMapper.Collection.csproj')
            self.assertEqual(project.findtext('PropertyGroup/Version'), collection)
            self.assertEqual(project.find('ItemGroup/PackageReference').get('Version'), f'[{engine}]')


if __name__ == '__main__':
    unittest.main()
