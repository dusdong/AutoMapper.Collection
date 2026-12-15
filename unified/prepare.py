"""导出集合 13 的本地研发工程，只接受经核准的同批引擎。"""
import argparse
import hashlib
import re
import subprocess
import xml.etree.ElementTree as ET
from datetime import datetime
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

BASE = '5301edbc689a9696bdd7c396452669434e75989a'
repo = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(['git', '--no-replace-objects', '-C', repo, *args])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('version', help='13.0.0-unified.YYYYMMDD.N，日期与引擎相同，N 为正整数')
    parser.add_argument('engine', type=Path)
    parser.add_argument('sha256')
    args = parser.parse_args()
    match = re.fullmatch(r'13\.0\.0-unified\.([0-9]{8})\.[1-9][0-9]*', args.version)
    if not match:
        parser.error('需要 13.0.0-unified.YYYYMMDD.N 版本')
    try:
        datetime.strptime(match[1], '%Y%m%d')
    except ValueError:
        parser.error('批次日期无效')
    data = args.engine.read_bytes()
    if hashlib.sha256(data).hexdigest() != args.sha256:
        raise ValueError(f'引擎包摘要不符 {args.engine}')
    with ZipFile(BytesIO(data)) as package:
        metadata = ET.fromstring(package.read('Du.AutoMapper.nuspec')).find('{*}metadata')
    version = metadata.findtext('{*}version', '')
    engine = re.fullmatch(r'16\.2\.0-unified\.([0-9]{8})\.[1-9][0-9]*', version)
    if metadata.findtext('{*}id') != 'Du.AutoMapper' or not engine or engine[1] != match[1]:
        raise ValueError(f'需要同批 Du.AutoMapper 16.2 引擎 {args.engine}')
    out = args.output.resolve()
    out.mkdir()
    src = 'src/AutoMapper.Collection'
    names = git('ls-tree', '-r', '--name-only', BASE, src)
    files = [n for n in names.decode().splitlines() if n.endswith(('.cs', '.csproj'))]
    for name in files + ['Directory.Build.props', 'version.props', 'LICENSE', 'icon.png']:
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_bytes(git('show', BASE + ':' + name))
    (out / '本地修改.md').write_bytes((repo / 'unified/README.md').read_bytes())
    project = out / src / 'AutoMapper.Collection.csproj'
    root = ET.parse(project)
    props = root.find('PropertyGroup')
    props.find('TargetFrameworks').text = 'net10.0'
    props.find('PackageId').text = 'Du.AutoMapper.Collection'
    props.find('AssemblyOriginatorKeyFile').text = str(repo / 'src/Key.snk')
    for key, value in dict(Version=args.version, AssemblyVersion='13.0.0.0',
                           EnableSourceControlManagerQueries='false', EnableSourceLink='false',
                           RepositoryCommit=BASE, SourceRevisionId=BASE, EmbedAllSources='true',
                           RepositoryUrl=props.findtext('PackageProjectUrl')).items():
        ET.SubElement(props, key).text = value
    for group in root.findall('ItemGroup'):
        for item in group.findall('PackageReference'):
            group.remove(item)
    group = root.find('ItemGroup')
    ET.SubElement(group, 'PackageReference', Include='Du.AutoMapper', Version=f'[{version}]')
    for name in ['LICENSE', '本地修改.md']:
        ET.SubElement(group, 'None', Include='../../' + name, Pack='true', PackagePath='')
    root.write(project, encoding='utf-8')


if __name__ == '__main__':
    main()
